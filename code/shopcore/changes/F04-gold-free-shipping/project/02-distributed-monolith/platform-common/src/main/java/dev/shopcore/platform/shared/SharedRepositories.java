package dev.shopcore.platform.shared;

import dev.shopcore.platform.cart.Cart;
import dev.shopcore.platform.fulfilment.FulfilmentModel;
import dev.shopcore.platform.ordering.Order;
import dev.shopcore.platform.payment.Payment;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/**
 * Repositories that lived inside monolith services, pulled into the shared library so every
 * service can reach every table. (This is exactly the coupling a distributed monolith carries.)
 */
public final class SharedRepositories {
    private SharedRepositories() {
    }

    public interface Carts extends JpaRepository<Cart, Long> {
    }

    public interface Orders extends JpaRepository<Order, Long> {
        Optional<Order> findByOrderRef(String orderRef);

        List<Order> findByCustomerIdOrderByCreatedAtDesc(long customerId, Pageable page);
    }

    public interface Payments extends JpaRepository<Payment, Long> {
        Optional<Payment> findByOrderRef(String orderRef);

        @Query("select count(p) from Payment p where p.customerId = :customerId and p.createdAt > :since")
        long countSince(@Param("customerId") long customerId, @Param("since") Instant since);
    }

    public interface Carriers extends JpaRepository<FulfilmentModel.Carrier, String> {
    }

    public interface Shipments extends JpaRepository<FulfilmentModel.Shipment, Long> {
        List<FulfilmentModel.Shipment> findByOrderRefOrderById(String orderRef);
    }

    public interface Messages extends JpaRepository<OutboundMessage, Long> {
        List<OutboundMessage> findByStatusOrderById(String status, Pageable page);
    }

    @Entity(name = "OutboundMessage")
    @Table(name = "outbound_messages")
    public static class OutboundMessage {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, length = 5)
        private String channel = "EMAIL";
        @Column(nullable = false, length = 120)
        private String recipient;
        @Column(nullable = false, length = 40)
        private String template;
        @Column(nullable = false, length = 1000)
        private String body;
        @Column(nullable = false, length = 8)
        private String status = "PENDING";
        private int attempts;
        @Column(nullable = false)
        private Instant createdAt = Instant.now();
        private Instant sentAt;

        protected OutboundMessage() {
        }

        public OutboundMessage(String recipient, String template, String body) {
            this.recipient = recipient;
            this.template = template;
            this.body = body;
        }

        public void delivered() {
            status = "SENT";
            sentAt = Instant.now();
        }
    }
}
