package dev.shopcore.messaging;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/** Outbox and inbox tables; each service keeps its own copy in its own database. */
public final class MessagingModel {
    private MessagingModel() {
    }

    /** One row per (event, subscriber): written in the business transaction, delivered afterwards. */
    @Entity(name = "OutboxEntry")
    @Table(name = "outbox", indexes = @Index(name = "ix_outbox_due", columnList = "status, next_attempt_at"))
    public static class OutboxEntry {
        @Id
        @Column(length = 80)
        private String id;
        @Column(nullable = false, length = 40)
        private String eventId;
        @Column(nullable = false, length = 40)
        private String type;
        @Column(nullable = false, length = 40)
        private String destination;
        @Column(nullable = false, length = 8000)
        private String payload;
        @Column(nullable = false, length = 8)
        private String status = "PENDING";
        private int attempts;
        @Column(nullable = false)
        private Instant createdAt = Instant.now();
        @Column(nullable = false)
        private Instant nextAttemptAt = Instant.now();

        protected OutboxEntry() {
        }

        OutboxEntry(String eventId, String type, String destination, String payload) {
            this.id = eventId + ":" + destination;
            this.eventId = eventId;
            this.type = type;
            this.destination = destination;
            this.payload = payload;
        }

        void delivered() {
            status = "SENT";
        }

        /** Exponential back-off, capped at 30 s; gives up (DEAD) after 20 attempts. */
        void failed() {
            attempts++;
            long delayMs = Math.min(30_000, 100L << Math.min(attempts, 9));
            nextAttemptAt = Instant.now().plusMillis(delayMs);
            if (attempts >= 20) {
                status = "DEAD";
            }
        }

        public String getEventId() {
            return eventId;
        }

        public String getType() {
            return type;
        }

        public String getDestination() {
            return destination;
        }

        public String getPayload() {
            return payload;
        }

        public Instant getCreatedAt() {
            return createdAt;
        }
    }

    /** Ids of events already handled, so a redelivery has no effect (idempotent consumer). */
    @Entity(name = "ProcessedEvent")
    @Table(name = "processed_events")
    public static class ProcessedEvent {
        @Id
        @Column(length = 40)
        private String eventId;
        @Column(nullable = false)
        private Instant processedAt = Instant.now();

        protected ProcessedEvent() {
        }

        ProcessedEvent(String eventId) {
            this.eventId = eventId;
        }
    }

    public interface Outbox extends JpaRepository<OutboxEntry, String> {
        @Query("select o from OutboxEntry o where o.status = 'PENDING' and o.nextAttemptAt <= :now order by o.createdAt")
        List<OutboxEntry> due(@Param("now") Instant now, Pageable page);

        long countByStatus(String status);
    }

    public interface Processed extends JpaRepository<ProcessedEvent, String> {
    }
}
