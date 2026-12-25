package dev.shopcore.ms.ordering.app;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventPublisher;
import dev.shopcore.messaging.Problems;
import dev.shopcore.messaging.ServiceClients;
import dev.shopcore.ms.ordering.domain.Cart;
import dev.shopcore.ms.ordering.domain.Order;
import dev.shopcore.ms.ordering.domain.Replicas;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Places an order from a cart. Everything that ordering owns or copies is local. Three batched
 * synchronous calls remain, because the answer is needed before the shopper sees "order placed":
 * the price quote, the stock reservation and the payment authorization. Points, coupon counting,
 * shipments and messages follow from the OrderPlaced event, written in the same local
 * transaction as the order (outbox), so it is never lost and never sent for a rolled-back order.
 */
@Service
public class CheckoutService {
    private static final Logger log = LoggerFactory.getLogger(CheckoutService.class);

    public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {
    }

    public record CheckoutResult(long orderId, String orderRef, String status, long subtotalCents, long discountCents,
                                 long taxCents, long shippingCents, long totalCents, int etaDays, List<String> applied) {
    }

    /** Wire shapes for the three calls; each service defines its own, nothing is shared. */
    record QuoteLine(long variantId, long categoryId, String taxClass, int qty) {
    }

    record QuoteRequest(String region, int loyaltyPercent, String couponCode, List<QuoteLine> lines) {
    }

    record ReserveLine(long variantId, int qty) {
    }

    record ReserveRequest(String orderRef, String region, List<ReserveLine> lines) {
    }

    record AuthorizeRequest(String orderRef, long customerId, long amountCents, String cardToken, String customerTier) {
    }

    private final CartService carts;
    private final ReplicaService replicas;
    private final OrderService orders;
    private final ServiceClients clients;
    private final EventPublisher events;
    private final TransactionTemplate tx;

    CheckoutService(CartService carts, ReplicaService replicas, OrderService orders, ServiceClients clients,
                    EventPublisher events, TransactionTemplate tx) {
        this.carts = carts;
        this.replicas = replicas;
        this.orders = orders;
        this.clients = clients;
        this.events = events;
        this.tx = tx;
    }

    public CheckoutResult checkout(CheckoutRequest req) {
        // 1. local: cart, customer copy, address copy, variant copies
        Cart cart = carts.forCheckout(req.cartId());
        Replicas.CustomerReplica customer = replicas.customer(cart.getCustomerId());
        Replicas.AddressReplica ship = replicas.shippingAddress(customer.getCustomerId(), req.addressId());
        List<Long> ids = cart.getLines().stream().map(Cart.Line::getVariantId).toList();
        Map<Long, Replicas.VariantReplica> variants = replicas.variants(ids);

        // 2. sync call 1 of 3: one batched quote for the whole cart
        JsonNode quote = clients.post("ms-pricing", "/pricing/quote", new QuoteRequest(ship.getRegion(),
                customer.getLoyaltyPercent(), req.couponCode(), cart.getLines().stream().map(l -> {
                    Replicas.VariantReplica v = variants.get(l.getVariantId());
                    return new QuoteLine(v.getVariantId(), v.getCategoryId(), v.getTaxClass(), l.getQty());
                }).toList()), JsonNode.class);

        // 3. sync call 2 of 3: one batched reservation for the whole cart
        String orderRef = UUID.randomUUID().toString();
        JsonNode hold = clients.post("ms-inventory", "/reservations", new ReserveRequest(orderRef, ship.getRegion(),
                cart.getLines().stream().map(l -> new ReserveLine(l.getVariantId(), l.getQty())).toList()), JsonNode.class);
        List<Map<String, Object>> allocations = new ArrayList<>();
        Map<String, int[]> parcels = new LinkedHashMap<>();
        for (JsonNode a : hold.path("allocations")) {
            int weight = variants.get(a.path("variantId").asLong()).getWeightGrams();
            allocations.add(Map.of("warehouseId", a.path("warehouseId").asLong(), "warehouseRegion", a.path("warehouseRegion").asText(),
                    "qty", a.path("qty").asInt(), "unitWeightGrams", weight));
            parcels.computeIfAbsent(a.path("warehouseId").asText() + "|" + a.path("warehouseRegion").asText(), k -> new int[1])[0]
                    += a.path("qty").asInt() * weight;
        }

        // shipping from the local rate-card copy (no call)
        Replicas.CarrierReplica best = null;
        long shippingCents = Long.MAX_VALUE;
        int eta = 0;
        for (Replicas.CarrierReplica c : replicas.rateCard().stream().sorted(Comparator.comparing(Replicas.CarrierReplica::getCode)).toList()) {
            long cents = 0;
            int e = 0;
            for (Map.Entry<String, int[]> p : parcels.entrySet()) {
                int zone = p.getKey().endsWith("|" + ship.getRegion()) ? 1 : 2;
                cents += c.price(p.getValue()[0], zone);
                e = Math.max(e, c.etaDays(zone));
            }
            if (cents < shippingCents) {
                shippingCents = cents;
                eta = e;
                best = c;
            }
        }
        if (best == null) {
            release(orderRef);
            throw Problems.Problem.rule("no-carrier", "no carrier configured");
        }
        if ("GOLD".equals(customer.getTier())) {
            shippingCents = 0;   // F04
        }
        long total = quote.path("totalCents").asLong() + shippingCents;

        // 4. sync call 3 of 3: authorize; a decline or outage releases the hold (compensation)
        JsonNode auth;
        try {
            auth = clients.post("ms-payment", "/payments/authorize",
                    new AuthorizeRequest(orderRef, customer.getCustomerId(), total, req.cardToken(), customer.getTier()), JsonNode.class);
        } catch (RuntimeException e) {
            release(orderRef);
            throw e;
        }
        if (!"AUTHORIZED".equals(auth.path("status").asText())) {
            release(orderRef);
            throw Problems.Problem.rule("payment-declined", "payment declined: " + auth.path("declineReason").asText());
        }

        // 5. one local transaction: order rows + cart closed + OrderPlaced in the outbox
        String carrierCode = best.getCode();
        long ship$ = shippingCents;
        int etaDays = eta;
        Order order = tx.execute(s -> {
            Order o = new Order(orderRef, customer.getCustomerId(),
                    new Order.ShipTo(ship.getLine1(), ship.getCity(), ship.getRegion(), ship.getPostalCode()),
                    quote.path("subtotalCents").asLong(), quote.path("discountCents").asLong(), quote.path("taxCents").asLong(),
                    ship$, quote.path("couponCode").isNull() ? null : quote.path("couponCode").asText(null));
            Map<Long, JsonNode> priced = new HashMap<>();
            quote.path("lines").forEach(l -> priced.put(l.path("variantId").asLong(), l));
            for (Cart.Line l : cart.getLines()) {
                JsonNode p = priced.get(l.getVariantId());
                o.addLine(l.getVariantId(), variants.get(l.getVariantId()).getSku(), l.getQty(), p.path("unitCents").asLong(),
                        p.path("discountCents").asLong(), p.path("taxCents").asLong());
            }
            o.setGiftMessage(req.giftMessage());
            o.moveTo(Order.Status.PAID);
            orders.save(o);
            carts.close(cart.getId());
            events.publish("OrderPlaced", Map.of("orderId", o.getId(), "orderRef", orderRef, "customerId", o.getCustomerId(),
                    "totalCents", o.getTotalCents(), "couponCode", o.getCouponCode() == null ? "" : o.getCouponCode(),
                    "etaDays", etaDays, "carrierCode", carrierCode, "toRegion", ship.getRegion(), "allocations", allocations,
                    "lines", o.getLines().stream().map(x -> Map.of("variantId", x.getVariantId(), "sku", x.getSku(),
                            "qty", x.getQty(), "unitCents", x.getUnitCents())).toList()));
            return o;
        });
        List<String> applied = new ArrayList<>();
        quote.path("applied").forEach(a -> applied.add(a.asText()));
        return new CheckoutResult(order.getId(), orderRef, order.getStatus().name(), order.getSubtotalCents(),
                order.getDiscountCents(), order.getTaxCents(), order.getShippingCents(), order.getTotalCents(), etaDays, applied);
    }

    private void release(String orderRef) {
        try {
            clients.delete("ms-inventory", "/reservations/{ref}", orderRef);
        } catch (RuntimeException e) {
            log.warn("could not release hold {} now; it expires on its own: {}", orderRef, e.getMessage());
        }
    }
}
