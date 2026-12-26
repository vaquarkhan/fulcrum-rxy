package dev.shopcore.monolith.notification;

import dev.shopcore.monolith.common.Events;
import dev.shopcore.monolith.customer.Customer;
import dev.shopcore.monolith.customer.CustomerService;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

/**
 * Customer messages. Events are turned into rendered messages in an outbox table after the order
 * commits; a dispatcher hands them to the (simulated) email/SMS provider with retries.
 */
@Service
public class NotificationService {

    public enum Channel { EMAIL, SMS }

    public enum MessageStatus { PENDING, SENT, FAILED }

    @Entity(name = "OutboundMessage")
    @Table(name = "outbound_messages", indexes = @Index(name = "ix_message_status", columnList = "status, id"))
    public static class OutboundMessage {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Enumerated(EnumType.STRING)
        @Column(nullable = false, length = 5)
        private Channel channel;
        @Column(nullable = false, length = 120)
        private String recipient;
        @Column(nullable = false, length = 40)
        private String template;
        @Column(nullable = false, length = 1000)
        private String body;
        @Enumerated(EnumType.STRING)
        @Column(nullable = false, length = 8)
        private MessageStatus status = MessageStatus.PENDING;
        private int attempts;
        @Column(nullable = false)
        private Instant createdAt = Instant.now();
        private Instant sentAt;

        protected OutboundMessage() {
        }

        OutboundMessage(Channel channel, String recipient, String template, String body) {
            this.channel = channel;
            this.recipient = recipient;
            this.template = template;
            this.body = body;
        }

        void delivered() {
            status = MessageStatus.SENT;
            sentAt = Instant.now();
        }

        void failedAttempt() {
            attempts++;
            if (attempts >= MAX_ATTEMPTS) {
                status = MessageStatus.FAILED;
            }
        }
    }

    public interface Messages extends JpaRepository<OutboundMessage, Long> {
        List<OutboundMessage> findByStatusOrderById(MessageStatus status, Pageable page);

        long countByStatus(MessageStatus status);
    }

    static final int MAX_ATTEMPTS = 5;

    private static final Map<String, String> TEMPLATES = Map.of(
            "order-confirmed", "Hi {name}, thanks for order {ref}. Total {total}. Expected in {eta} days.",
            "order-shipped", "Hi {name}, order {ref} is on its way. Tracking {tracking}.",
            "order-cancelled", "Hi {name}, order {ref} was cancelled. {total} is on its way back to you.");

    private final Messages messages;
    private final CustomerService customers;

    NotificationService(Messages messages, CustomerService customers) {
        this.messages = messages;
        this.customers = customers;
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onOrderPlaced(Events.OrderPlaced e) {
        enqueue(e.customerId(), "order-confirmed", Map.of("ref", e.orderRef(), "total", money(e.totalCents()),
                "eta", String.valueOf(e.etaDays())));
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onOrderShipped(Events.OrderShipped e) {
        enqueue(e.customerId(), "order-shipped", Map.of("ref", e.orderRef(), "tracking", e.trackingNo()));
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onOrderCancelled(Events.OrderCancelled e) {
        enqueue(e.customerId(), "order-cancelled", Map.of("ref", e.orderRef(), "total", money(e.refundCents())));
    }

    /** Simulated provider: accepts every message. A real one would be an HTTP call with a timeout. */
    @Scheduled(fixedDelay = 200)
    @Transactional
    public void dispatch() {
        for (OutboundMessage m : messages.findByStatusOrderById(MessageStatus.PENDING, Pageable.ofSize(200))) {
            try {
                m.delivered();
            } catch (RuntimeException ex) {
                m.failedAttempt();
            }
        }
    }

    @Transactional(readOnly = true)
    public long pending() {
        return messages.countByStatus(MessageStatus.PENDING);
    }

    private void enqueue(long customerId, String template, Map<String, String> params) {
        Customer c = customers.get(customerId);
        String body = TEMPLATES.get(template).replace("{name}", c.getFullName());
        for (Map.Entry<String, String> p : params.entrySet()) {
            body = body.replace("{" + p.getKey() + "}", p.getValue());
        }
        messages.save(new OutboundMessage(Channel.EMAIL, c.getEmail(), template, body));
    }

    static String money(long cents) {
        return String.format("$%d.%02d", cents / 100, cents % 100);
    }
}
