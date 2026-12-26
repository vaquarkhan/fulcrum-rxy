package dev.shopcore.dm.checkout;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.Remote;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * The monolith's checkout, unchanged in its steps, with every in-process call replaced by a
 * synchronous HTTP call to the service that now owns that table. Catalog, price, promotion, tax
 * and inventory are called once per cart line. There is no shared transaction, so failures are
 * undone by hand (compensation) and anything not undone waits for the stock-hold expiry.
 */
@Service
class CheckoutService {
    private static final Logger log = LoggerFactory.getLogger(CheckoutService.class);
    private final Remote remote;

    CheckoutService(Remote remote) {
        this.remote = remote;
    }

    Dtos.CheckoutResult checkout(Dtos.CheckoutRequest req) {
        // 1. what, who, where
        Dtos.CartView cart = remote.get("dm-cart", "/carts/{id}", Dtos.CartView.class, req.cartId());
        if (!"OPEN".equals(cart.status())) {
            throw new Errors.BusinessRule("cart-closed", "cart " + cart.id() + " is " + cart.status());
        }
        if (cart.lines().isEmpty()) {
            throw new Errors.BusinessRule("empty-cart", "cart is empty");
        }
        Dtos.CustomerInfo customer = remote.get("dm-customer", "/customers/{id}", Dtos.CustomerInfo.class, cart.customerId());
        Dtos.ShippingAddress ship = req.addressId() == null
                ? remote.get("dm-customer", "/customers/{id}/shipping-address", Dtos.ShippingAddress.class, customer.id())
                : remote.get("dm-customer", "/customers/{id}/shipping-address?addressId={a}", Dtos.ShippingAddress.class,
                customer.id(), req.addressId());

        // 2. price it, one line at a time
        Map<Long, Dtos.VariantInfo> variants = new LinkedHashMap<>();
        long[] unit = new long[cart.lines().size()];
        long[] gross = new long[unit.length];
        long[] lineDiscount = new long[unit.length];
        List<String> applied = new ArrayList<>();
        for (int i = 0; i < cart.lines().size(); i++) {
            Dtos.CartLineView l = cart.lines().get(i);
            Dtos.VariantInfo v = remote.get("dm-catalog", "/variants/{id}", Dtos.VariantInfo.class, l.variantId());
            variants.put(v.variantId(), v);
            unit[i] = remote.get("dm-price", "/prices/{id}", Dtos.PriceInfo.class, l.variantId()).listPriceCents();
            gross[i] = unit[i] * l.qty();
            Dtos.LineDiscount d = remote.post("dm-promotion", "/promotions/line",
                    new Dtos.LineDiscountRequest(v.variantId(), v.categoryId(), l.qty(), unit[i]), Dtos.LineDiscount.class);
            lineDiscount[i] = d.discountCents();
            applied.addAll(d.applied());
        }
        long subtotal = sum(gross);
        long afterLines = subtotal - sum(lineDiscount);
        Dtos.CartDiscount cartDiscount = remote.post("dm-promotion", "/promotions/cart",
                new Dtos.CartDiscountRequest(afterLines, customer.loyaltyPercent(), req.couponCode()), Dtos.CartDiscount.class);
        applied.addAll(cartDiscount.applied());
        long allocated = 0;
        long tax = 0;
        long[] share = new long[unit.length];
        long[] lineTax = new long[unit.length];
        for (int i = 0; i < cart.lines().size(); i++) {
            long lineAfter = gross[i] - lineDiscount[i];
            share[i] = i == unit.length - 1 ? cartDiscount.discountCents() - allocated
                    : afterLines == 0 ? 0 : cartDiscount.discountCents() * lineAfter / afterLines;
            allocated += share[i];
            Dtos.VariantInfo v = variants.get(cart.lines().get(i).variantId());
            int rate = remote.get("dm-tax", "/tax/{r}/{c}", Dtos.TaxRate.class, ship.region(), v.taxClass()).ratePermille();
            lineTax[i] = (lineAfter - share[i]) * rate / 1000;
            tax += lineTax[i];
        }
        long discount = sum(lineDiscount) + cartDiscount.discountCents();

        // 3. hold stock, one line at a time; compensate if any line fails
        String orderRef = UUID.randomUUID().toString();
        List<Dtos.AllocatedLine> allocatedLines = new ArrayList<>();
        try {
            for (Dtos.CartLineView l : cart.lines()) {
                Dtos.ReservedLine r = remote.post("dm-inventory", "/reservations/lines",
                        new Dtos.ReserveLineRequest(orderRef, ship.region(), l.variantId(), l.qty()), Dtos.ReservedLine.class);
                allocatedLines.add(new Dtos.AllocatedLine(r.warehouseId(), r.warehouseRegion(), r.qty(),
                        variants.get(l.variantId()).weightGrams()));
            }
        } catch (RuntimeException e) {
            compensateStock(orderRef);
            throw e;
        }
        Dtos.ShippingQuote shipping = remote.post("dm-shipping", "/shipping/quote",
                new Dtos.ShippingQuoteRequest(ship.region(), parcels(allocatedLines)), Dtos.ShippingQuote.class);
        long shippingCents = "GOLD".equals(customer.tier()) ? 0 : shipping.cents();   // F04
        long total = subtotal - discount + tax + shippingCents;

        // 4. take the money
        Dtos.Authorization auth;
        try {
            auth = remote.post("dm-payment", "/payments/authorize",
                    new Dtos.AuthorizeRequest(orderRef, customer.id(), total, req.cardToken()), Dtos.Authorization.class);
        } catch (RuntimeException e) {
            compensateStock(orderRef);
            throw e;
        }
        if (!auth.approved()) {
            compensateStock(orderRef);
            throw new Errors.BusinessRule("payment-declined", "payment declined: " + auth.declineReason());
        }

        // 5. record the order, open shipments, redeem coupon, close cart, points, message
        List<Dtos.OrderLineData> lines = new ArrayList<>();
        for (int i = 0; i < cart.lines().size(); i++) {
            Dtos.CartLineView l = cart.lines().get(i);
            lines.add(new Dtos.OrderLineData(l.variantId(), variants.get(l.variantId()).sku(), l.qty(), unit[i],
                    lineDiscount[i] + share[i], lineTax[i]));
        }
        Dtos.OrderCreated order;
        try {
            order = remote.post("dm-order", "/orders", new Dtos.CreateOrderRequest(orderRef, customer.id(), ship, subtotal,
                    discount, tax, shippingCents, cartDiscount.couponCode(), lines, req.giftMessage()), Dtos.OrderCreated.class);
            remote.post("dm-shipping", "/shipments/allocate",
                    new Dtos.AllocateRequest(orderRef, ship.region(), shipping.carrierCode(), allocatedLines), List.class);
            remote.postNoBody("dm-order", "/orders/{ref}/advance", new Dtos.AdvanceRequest("ALLOCATED"), orderRef);
            if (cartDiscount.couponCode() != null) {
                remote.postNoBody("dm-promotion", "/coupons/{code}/redeem", null, cartDiscount.couponCode());
            }
            remote.postNoBody("dm-cart", "/carts/{id}/close", null, cart.id());
        } catch (RuntimeException e) {
            log.warn("checkout {} failed after payment; refunding and releasing stock", orderRef);
            safely(() -> remote.post("dm-payment", "/payments/{ref}/refund", null, Map.class, orderRef));
            compensateStock(orderRef);
            throw e;
        }
        // best effort after the order exists: a failure here does not undo the sale
        safely(() -> remote.post("dm-customer", "/customers/{id}/points", new Dtos.PointsRequest(order.totalCents(), false),
                Dtos.CustomerInfo.class, customer.id()));
        safely(() -> remote.postNoBody("dm-notification", "/notifications", new Dtos.NotifyRequest(customer.id(), "order-confirmed",
                Map.of("ref", orderRef, "total", money(order.totalCents()), "eta", String.valueOf(shipping.etaDays())))));
        return new Dtos.CheckoutResult(order.orderId(), orderRef, "ALLOCATED", subtotal, discount, tax, shippingCents,
                order.totalCents(), shipping.etaDays(), applied);
    }

    private void compensateStock(String orderRef) {
        safely(() -> remote.postNoBody("dm-inventory", "/reservations/{ref}/release", null, orderRef));
    }

    private static void safely(Runnable r) {
        try {
            r.run();
        } catch (RuntimeException e) {
            log.warn("compensation or follow-up step failed: {}", e.getMessage());
        }
    }

    static List<Dtos.Parcel> parcels(List<Dtos.AllocatedLine> lines) {
        Map<Long, int[]> weight = new LinkedHashMap<>();
        Map<Long, String> region = new LinkedHashMap<>();
        for (Dtos.AllocatedLine l : lines) {
            weight.computeIfAbsent(l.warehouseId(), k -> new int[1])[0] += l.qty() * l.unitWeightGrams();
            region.put(l.warehouseId(), l.warehouseRegion());
        }
        return weight.entrySet().stream().map(e -> new Dtos.Parcel(region.get(e.getKey()), e.getValue()[0])).toList();
    }

    static long sum(long[] v) {
        long s = 0;
        for (long x : v) {
            s += x;
        }
        return s;
    }

    static String money(long cents) {
        return String.format("$%d.%02d", cents / 100, cents % 100);
    }
}
