package dev.shopcore.platform.common;

import java.util.List;

/** In-process domain events. The monolith publishes them with Spring's ApplicationEventPublisher. */
public final class Events {
    private Events() {
    }

    public record OrderLineEvent(long variantId, String sku, int qty, long unitCents) {
    }

    public record OrderPlaced(long orderId, String orderRef, long customerId, long totalCents, int etaDays,
                              List<OrderLineEvent> lines) {
    }

    public record OrderShipped(long orderId, String orderRef, long customerId, String trackingNo) {
    }

    public record OrderCancelled(long orderId, String orderRef, long customerId, long refundCents) {
    }

    public record StockLow(long variantId, long warehouseId, long available) {
    }
}
