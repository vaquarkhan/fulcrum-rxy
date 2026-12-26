package dev.shopcore.ms.notification.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public final class NotificationModel {
    private NotificationModel() {
    }

    /** Who to write to; a copy fed by CustomerUpserted. */
    @Entity(name = "Contact")
    @Table(name = "contacts")
    public static class Contact {
        @Id
        private Long customerId;
        @Column(nullable = false, length = 120)
        private String email;
        @Column(nullable = false, length = 120)
        private String fullName;

        protected Contact() {
        }

        public Contact(long customerId, String email, String fullName) {
            this.customerId = customerId;
            this.email = email;
            this.fullName = fullName;
        }

        public String getEmail() {
            return email;
        }

        public String getFullName() {
            return fullName;
        }
    }

    @Entity(name = "OutboundMessage")
    @Table(name = "outbound_messages", indexes = @Index(name = "ix_message_status", columnList = "status, id"))
    public static class OutboundMessage {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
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

    public interface Contacts extends JpaRepository<Contact, Long> {
    }

    public interface Messages extends JpaRepository<OutboundMessage, Long> {
        List<OutboundMessage> findByStatusOrderById(String status, Pageable page);

        long countByStatus(String status);
    }
}
