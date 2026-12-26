package dev.shopcore.ms.notification.app;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.ServiceClients;
import dev.shopcore.ms.notification.domain.NotificationModel;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.data.domain.Pageable;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

@Service
public class NotificationService implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(NotificationService.class);

    private static final Map<String, String> TEMPLATES = Map.of(
            "order-confirmed", "Hi {name}, thanks for order {ref}. Total {total}. Expected in {eta} days.",
            "order-shipped", "Hi {name}, order {ref} is on its way. Tracking {tracking}.",
            "order-cancelled", "Hi {name}, order {ref} was cancelled. {total} is on its way back to you.");

    private final NotificationModel.Contacts contacts;
    private final NotificationModel.Messages messages;
    private final ServiceClients clients;
    private final TransactionTemplate tx;

    NotificationService(NotificationModel.Contacts contacts, NotificationModel.Messages messages, ServiceClients clients,
                        TransactionTemplate tx) {
        this.contacts = contacts;
        this.messages = messages;
        this.clients = clients;
        this.tx = tx;
    }

    @Transactional
    public void upsertContact(JsonNode c) {
        contacts.save(new NotificationModel.Contact(c.path("customerId").asLong(), c.path("email").asText(),
                c.path("fullName").asText()));
    }

    @Transactional
    public void send(long customerId, String template, Map<String, String> params) {
        NotificationModel.Contact c = contacts.findById(customerId).orElse(null);
        if (c == null) {
            log.warn("no contact for customer {} yet; message {} skipped", customerId, template);
            return;
        }
        String body = TEMPLATES.get(template).replace("{name}", c.getFullName());
        for (Map.Entry<String, String> p : params.entrySet()) {
            body = body.replace("{" + p.getKey() + "}", p.getValue());
        }
        messages.save(new NotificationModel.OutboundMessage(c.getEmail(), template, body));
    }

    @Scheduled(fixedDelay = 200)
    @Transactional
    public void dispatch() {
        messages.findByStatusOrderById("PENDING", Pageable.ofSize(200)).forEach(NotificationModel.OutboundMessage::delivered);
    }

    /** One-time bootstrap of the contact copy from ms-customer. */
    @Override
    public void run(ApplicationArguments args) throws InterruptedException {
        for (int page = 0; ; page++) {
            JsonNode batch = null;
            for (int i = 0; i < 120 && batch == null; i++) {
                try {
                    batch = clients.get("ms-customer", "/customers/snapshot?page={p}&size=500", JsonNode.class, page);
                } catch (RuntimeException e) {
                    Thread.sleep(500);
                }
            }
            if (batch == null || !batch.isArray() || batch.isEmpty()) {
                return;
            }
            JsonNode b = batch;
            tx.executeWithoutResult(s -> b.forEach(this::upsertContact));
        }
    }

    public static String money(long cents) {
        return String.format("$%d.%02d", cents / 100, cents % 100);
    }
}
