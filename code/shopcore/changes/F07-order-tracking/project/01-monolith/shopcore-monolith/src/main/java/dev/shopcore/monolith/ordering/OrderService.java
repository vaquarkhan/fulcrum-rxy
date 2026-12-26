package dev.shopcore.monolith.ordering;

import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.common.Events;
import dev.shopcore.monolith.inventory.InventoryService;
import dev.shopcore.monolith.payment.PaymentService;
import dev.shopcore.monolith.pricing.PricingService;
import java.util.List;
import java.util.Optional;
import org.springframework.context.ApplicationEventPublisher;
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
    private final InventoryService inventory;
    private final PaymentService payments;
    private final PricingService pricing;
    private final ApplicationEventPublisher events;

    OrderService(Orders orders, InventoryService inventory, PaymentService payments, PricingService pricing,
                 ApplicationEventPublisher events) {
        this.orders = orders;
        this.inventory = inventory;
        this.payments = payments;
        this.pricing = pricing;
        this.events = events;
    }

    @Transactional
    public Order save(Order o) {
        return orders.save(o);
    }

    @Transactional(readOnly = true)
    public Order get(long id) {
        Order o = orders.findById(id).orElseThrow(() -> new Errors.NotFound("order", id));
        o.getLines().size();
        return o;
    }

    @Transactional(readOnly = true)
    public Order byRef(String ref) {
        Order o = orders.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("order", ref));
        o.getLines().size();
        return o;
    }

    @Transactional(readOnly = true)
    public List<Order> history(long customerId, int limit) {
        return orders.findByCustomerIdOrderByCreatedAtDesc(customerId, Pageable.ofSize(Math.min(limit, 100)));
    }

    @Transactional
    public void advance(String ref, Order.Status target) {
        orders.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("order", ref)).moveTo(target);
    }

    /**
     * Cancels before shipping: releases the stock hold, voids or refunds the payment, gives the
     * coupon use back, and (after commit) reverses loyalty points and notifies the customer.
     */
    @Transactional
    public Order cancel(long id) {
        Order o = get(id);
        if (!o.cancellable()) {
            throw new Errors.Conflict("order " + o.getOrderRef() + " can no longer be cancelled (" + o.getStatus() + ")");
        }
        inventory.release(o.getOrderRef());
        long refunded = payments.refund(o.getOrderRef());
        if (o.getCouponCode() != null) {
            pricing.releaseCoupon(o.getCouponCode());
        }
        o.moveTo(Order.Status.CANCELLED);
        events.publishEvent(new Events.OrderCancelled(o.getId(), o.getOrderRef(), o.getCustomerId(), refunded));
        return o;
    }
}
