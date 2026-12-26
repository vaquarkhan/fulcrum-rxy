package dev.shopcore.messaging;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import dev.shopcore.probe.ProbeRegistry;
import java.util.List;
import java.util.UUID;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Publishes an event by writing one outbox row per subscriber in the CALLER's transaction, so the
 * business change and the event commit or roll back together. Delivery happens later, off the
 * request path; the request only pays for the insert, which is what the probe records.
 */
public class EventPublisher {
    private final MessagingModel.Outbox outbox;
    private final Subscriptions subscriptions;
    private final ObjectMapper json;
    private final ProbeRegistry probe;

    EventPublisher(MessagingModel.Outbox outbox, Subscriptions subscriptions, ObjectMapper json, ProbeRegistry probe) {
        this.outbox = outbox;
        this.subscriptions = subscriptions;
        this.json = json;
        this.probe = probe;
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public String publish(String type, Object payload) {
        String eventId = UUID.randomUUID().toString();
        String body;
        try {
            body = json.writeValueAsString(new Envelope(eventId, type, payload));
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("event " + type + " is not serialisable", e);
        }
        List<String> targets = subscriptions.subscribersOf(type);
        for (String target : targets) {
            long t0 = System.nanoTime();
            outbox.save(new MessagingModel.OutboxEntry(eventId, type, target, body));
            // "~event" keeps the hand-off apart from synchronous calls to the same service
            probe.recordOutbound(target + "~event", System.nanoTime() - t0, true, false);
        }
        return eventId;
    }

    /** Wire format of every event. */
    public record Envelope(String id, String type, Object payload) {
    }
}
