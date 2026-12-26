package dev.shopcore.dm.notification;

import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Remote;
import dev.shopcore.platform.shared.SharedRepositories;
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.data.domain.Pageable;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@EnableScheduling
@Import(PlatformConfig.class)
public class NotificationApplication {
    public static void main(String[] args) {
        SpringApplication.run(NotificationApplication.class, args);
    }
}

@RestController
class NotificationController {
    private static final Map<String, String> TEMPLATES = Map.of(
            "order-confirmed", "Hi {name}, thanks for order {ref}. Total {total}. Expected in {eta} days.",
            "order-shipped", "Hi {name}, order {ref} is on its way. Tracking {tracking}.",
            "order-cancelled", "Hi {name}, order {ref} was cancelled. {total} is on its way back to you.");

    private final SharedRepositories.Messages messages;
    private final Remote remote;

    NotificationController(SharedRepositories.Messages messages, Remote remote) {
        this.messages = messages;
        this.remote = remote;
    }

    /** Called synchronously by checkout, shipping and order; looks the customer up synchronously too. */
    @PostMapping("/notifications")
    @Transactional
    void notify(@RequestBody Dtos.NotifyRequest req) {
        Dtos.CustomerInfo c = remote.get("dm-customer", "/customers/{id}", Dtos.CustomerInfo.class, req.customerId());
        String body = TEMPLATES.getOrDefault(req.template(), req.template()).replace("{name}", c.fullName());
        for (Map.Entry<String, String> p : req.params().entrySet()) {
            body = body.replace("{" + p.getKey() + "}", p.getValue());
        }
        messages.save(new SharedRepositories.OutboundMessage(c.email(), req.template(), body));
    }

    @Scheduled(fixedDelay = 200)
    @Transactional
    void dispatch() {
        messages.findByStatusOrderById("PENDING", Pageable.ofSize(200)).forEach(SharedRepositories.OutboundMessage::delivered);
    }
}
