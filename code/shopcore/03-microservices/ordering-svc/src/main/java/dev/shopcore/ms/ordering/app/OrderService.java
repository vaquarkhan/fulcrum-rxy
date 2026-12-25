package dev.shopcore.ms.ordering.app;

import dev.shopcore.messaging.EventPublisher;
import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.ordering.domain.Order;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderService {

    public interface Orders extends JpaRepository<Order, Long> {
        Optional<Order> findByOrderRef(String orderRef);

        List<Order> findByCustomerIdOrderByCreatedAtDesc(long customerId, Pageable page);
    }

    private final Orders orders;
    private final EventPublisher events;

    OrderService(Orders orders, EventPublisher events) {
        this.orders = orders;
        this.events = events;
    }

    @Transactional
    public Order save(Order o) {
        return orders.save(o);
    }

    @Transactional(readOnly = true)
    public Order get(long id) {
        Order o = orders.findById(id).orElseThrow(() -> Problems.Problem.notFound("order", id));
        o.getLines().size();
        return o;
    }

    @Transactional(readOnly = true)
    public List<Order> history(long customerId, int limit) {
        return orders.findByCustomerIdOrderByCreatedAtDesc(customerId, Pageable.ofSize(Math.min(limit, 100)));
    }

    /**
     * Cancels locally and announces it. Inventory, payment, pricing, fulfilment, customer and
     * notification each undo their part from the OrderCancelled event; none of them has to be up
     * for the cancellation to be accepted.
     */
    @Transactional
    public Order cancel(long id) {
        Order o = get(id);
        if (!o.cancellable()) {
            throw Problems.Problem.conflict("order " + o.getOrderRef() + " can no longer be cancelled (" + o.getStatus() + ")");
        }
        o.moveTo(Order.Status.CANCELLED);
        events.publish("OrderCancelled", Map.of("orderId", o.getId(), "orderRef", o.getOrderRef(), "customerId", o.getCustomerId(),
                "refundCents", o.getTotalCents(), "couponCode", o.getCouponCode() == null ? "" : o.getCouponCode()));
        return o;
    }

    /** ShipmentShipped: the order is on its way. */
    @Transactional
    public void markShipped(String orderRef, String trackingNo) {
        orders.findByOrderRef(orderRef).ifPresent(o -> {
            o.setTrackingNo(trackingNo);
            if (o.getStatus() == Order.Status.PAID) {
                o.moveTo(Order.Status.ALLOCATED);
            }
            if (o.getStatus() == Order.Status.ALLOCATED) {
                o.moveTo(Order.Status.SHIPPED);
            }
        });
    }
}
