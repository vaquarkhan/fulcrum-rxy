package dev.shopcore.monolith.checkout;

import dev.shopcore.monolith.cart.Cart;
import dev.shopcore.monolith.cart.CartService;
import dev.shopcore.monolith.catalog.CatalogService;
import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.common.Events;
import dev.shopcore.monolith.customer.Address;
import dev.shopcore.monolith.customer.Customer;
import dev.shopcore.monolith.customer.CustomerService;
import dev.shopcore.monolith.fulfilment.FulfilmentService;
import dev.shopcore.monolith.inventory.InventoryService;
import dev.shopcore.monolith.ordering.Order;
import dev.shopcore.monolith.ordering.OrderService;
import dev.shopcore.monolith.payment.PaymentService;
import dev.shopcore.monolith.pricing.PricingService;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Places an order from a cart. In the monolith every step is a method call inside ONE database
 * transaction: if payment is declined or stock runs out, everything (stock hold, coupon use,
 * order rows) rolls back together, and loyalty points and the confirmation message are produced
 * only after the commit.
 */
@Service
public class CheckoutService {

    public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {
    }

    public record CheckoutResult(long orderId, String orderRef, String status, long subtotalCents, long discountCents,
                                 long taxCents, long shippingCents, long totalCents, int etaDays, List<String> applied) {
    }

    private final CartService carts;
    private final CustomerService customers;
    private final CatalogService catalog;
    private final PricingService pricing;
    private final InventoryService inventory;
    private final PaymentService payments;
    private final OrderService orders;
    private final FulfilmentService fulfilment;
    private final ApplicationEventPublisher events;

    CheckoutService(CartService carts, CustomerService customers, CatalogService catalog, PricingService pricing,
                    InventoryService inventory, PaymentService payments, OrderService orders, FulfilmentService fulfilment,
                    ApplicationEventPublisher events) {
        this.carts = carts;
        this.customers = customers;
        this.catalog = catalog;
        this.pricing = pricing;
        this.inventory = inventory;
        this.payments = payments;
        this.orders = orders;
        this.fulfilment = fulfilment;
        this.events = events;
    }

    @Transactional
    public CheckoutResult checkout(CheckoutRequest req) {
        // 1. what is being bought, by whom, shipped where
        Cart cart = carts.forCheckout(req.cartId());
        Customer customer = customers.get(cart.getCustomerId());
        Address ship = customers.shippingAddress(customer.getId(), req.addressId());
        Map<Long, CatalogService.VariantInfo> variants = catalog.sellableVariants(CartService.variantIds(cart));

        // 2. price it
        List<PricingService.QuoteLine> quoteLines = cart.getLines().stream()
                .map(l -> {
                    CatalogService.VariantInfo v = variants.get(l.getVariantId());
                    return new PricingService.QuoteLine(v.variantId(), v.categoryId(), v.taxClass().name(), l.getQty());
                }).toList();
        PricingService.Quote quote = pricing.quote(new PricingService.QuoteRequest(ship.getRegion(),
                customer.getTier().discountPercent, req.couponCode(), quoteLines));

        // 3. hold stock, then price shipping from the warehouses that will ship it
        String orderRef = UUID.randomUUID().toString();
        InventoryService.ReservationResult hold = inventory.reserve(orderRef, ship.getRegion(),
                cart.getLines().stream().map(l -> new InventoryService.ReserveLine(l.getVariantId(), l.getQty())).toList());
        List<FulfilmentService.AllocatedLine> allocated = new ArrayList<>();
        for (InventoryService.Allocation a : hold.allocations()) {
            allocated.add(new FulfilmentService.AllocatedLine(a.warehouseId(), a.warehouseRegion(), a.qty(),
                    variants.get(a.variantId()).weightGrams()));
        }
        FulfilmentService.ShippingQuote shipping = fulfilment.quote(ship.getRegion(), FulfilmentService.parcels(allocated));
        long shippingCents = customer.getTier() == Customer.Tier.GOLD ? 0 : shipping.cents();   // F04
        long total = quote.totalCents() + shippingCents;

        // 4. take the money (a decline rolls back the stock hold and everything above)
        PaymentService.Authorization auth = payments.authorize(orderRef, customer.getId(), total, req.cardToken());
        if (!auth.approved()) {
            throw new Errors.BusinessRule("payment-declined", "payment declined: " + auth.declineReason());
        }

        // 5. record the order, open shipments, close the cart
        Order order = new Order(orderRef, customer.getId(),
                new Order.ShipTo(ship.getLine1(), ship.getCity(), ship.getRegion(), ship.getPostalCode()),
                quote.subtotalCents(), quote.discountCents(), quote.taxCents(), shippingCents, quote.couponCode());
        Map<Long, PricingService.PricedLine> priced = quote.lines().stream()
                .collect(Collectors.toMap(PricingService.PricedLine::variantId, Function.identity()));
        for (Cart.Line l : cart.getLines()) {
            PricingService.PricedLine p = priced.get(l.getVariantId());
            order.addLine(l.getVariantId(), variants.get(l.getVariantId()).sku(), l.getQty(), p.unitCents(),
                    p.discountCents(), p.taxCents());
        }
        order.setGiftMessage(req.giftMessage());
        order.moveTo(Order.Status.PAID);
        orders.save(order);
        fulfilment.allocate(orderRef, ship.getRegion(), shipping.carrierCode(), allocated);
        order.moveTo(Order.Status.ALLOCATED);
        if (quote.couponCode() != null) {
            pricing.redeemCoupon(quote.couponCode());
        }
        carts.close(cart.getId());

        // 6. after commit: loyalty points and confirmation message
        events.publishEvent(new Events.OrderPlaced(order.getId(), orderRef, customer.getId(), order.getTotalCents(),
                shipping.etaDays(), order.getLines().stream()
                .map(l -> new Events.OrderLineEvent(l.getVariantId(), l.getSku(), l.getQty(), l.getUnitCents())).toList()));
        return new CheckoutResult(order.getId(), orderRef, order.getStatus().name(), order.getSubtotalCents(),
                order.getDiscountCents(), order.getTaxCents(), order.getShippingCents(), order.getTotalCents(),
                shipping.etaDays(), quote.applied());
    }
}
