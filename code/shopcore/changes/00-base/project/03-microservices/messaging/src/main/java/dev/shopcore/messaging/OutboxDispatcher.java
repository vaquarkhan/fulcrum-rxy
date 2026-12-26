package dev.shopcore.messaging;

import dev.shopcore.probe.ProbeClients;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.Pageable;
import org.springframework.http.MediaType;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClient;

/** Delivers due outbox rows over HTTP with retries (at-least-once). Runs off the request path. */
public class OutboxDispatcher {
    private static final Logger log = LoggerFactory.getLogger(OutboxDispatcher.class);

    private final MessagingModel.Outbox outbox;
    private final Subscriptions subscriptions;
    private final ProbeClients probe;
    private final Map<String, RestClient> clients = new ConcurrentHashMap<>();
    private final String self;

    OutboxDispatcher(MessagingModel.Outbox outbox, Subscriptions subscriptions, ProbeClients probe, String self) {
        this.outbox = outbox;
        this.subscriptions = subscriptions;
        this.probe = probe;
        this.self = self;
    }

    @Scheduled(fixedDelayString = "${messaging.dispatch-interval-ms:50}")
    @Transactional
    public void dispatch() {
        List<MessagingModel.OutboxEntry> due = outbox.due(Instant.now(), Pageable.ofSize(200));
        for (MessagingModel.OutboxEntry e : due) {
            try {
                client(e.getDestination()).post().uri("/events").contentType(MediaType.APPLICATION_JSON)
                        .body(e.getPayload()).retrieve().toBodilessEntity();
                e.delivered();
            } catch (RuntimeException ex) {
                e.failed();
                log.debug("delivery of {} to {} failed: {}", e.getType(), e.getDestination(), ex.getMessage());
            }
        }
    }

    public long pending() {
        return outbox.countByStatus("PENDING");
    }

    private RestClient client(String destination) {
        // "#delivery" keeps background delivery time separate from the request-path hand-off
        return clients.computeIfAbsent(destination,
                d -> probe.client(d + "#delivery", subscriptions.endpoint(d), true, self + "~event"));
    }
}
