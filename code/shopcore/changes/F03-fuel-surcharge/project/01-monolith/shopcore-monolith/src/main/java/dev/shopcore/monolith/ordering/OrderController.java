package dev.shopcore.monolith.ordering;

import java.time.Instant;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class OrderController {

    record LineView(long variantId, String sku, int qty, long unitCents, long discountCents, long taxCents) {
    }

    record OrderView(long id, String orderRef, long customerId, String status, long subtotalCents, long discountCents,
                     long taxCents, long shippingCents, long totalCents, String couponCode, String shipRegion,
                     Instant createdAt, List<LineView> lines) {
        static OrderView of(Order o) {
            return new OrderView(o.getId(), o.getOrderRef(), o.getCustomerId(), o.getStatus().name(), o.getSubtotalCents(),
                    o.getDiscountCents(), o.getTaxCents(), o.getShippingCents(), o.getTotalCents(), o.getCouponCode(),
                    o.getShipTo().getRegion(), o.getCreatedAt(),
                    o.getLines().stream().map(l -> new LineView(l.getVariantId(), l.getSku(), l.getQty(), l.getUnitCents(),
                            l.getDiscountCents(), l.getTaxCents())).toList());
        }
    }

    record OrderSummary(long id, String orderRef, String status, long totalCents, Instant createdAt) {
    }

    private final OrderService service;

    OrderController(OrderService service) {
        this.service = service;
    }

    @GetMapping("/orders/{id}")
    OrderView get(@PathVariable long id) {
        return OrderView.of(service.get(id));
    }

    @GetMapping("/customers/{customerId}/orders")
    List<OrderSummary> history(@PathVariable long customerId, @RequestParam(defaultValue = "20") int limit) {
        return service.history(customerId, limit).stream()
                .map(o -> new OrderSummary(o.getId(), o.getOrderRef(), o.getStatus().name(), o.getTotalCents(), o.getCreatedAt()))
                .toList();
    }

    @PostMapping("/orders/{id}/cancel")
    OrderView cancel(@PathVariable long id) {
        return OrderView.of(service.cancel(id));
    }
}
