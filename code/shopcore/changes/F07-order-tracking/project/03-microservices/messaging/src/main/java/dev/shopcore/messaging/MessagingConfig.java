package dev.shopcore.messaging;

import com.fasterxml.jackson.databind.ObjectMapper;
import dev.shopcore.probe.ProbeClients;
import java.util.List;
import java.util.Map;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.Environment;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * Import this from a service's application class. The service must also include
 * "dev.shopcore.messaging" in its @EntityScan and @EnableJpaRepositories packages.
 */
@Configuration
@EnableScheduling
@org.springframework.context.annotation.Import(Problems.Advice.class)
public class MessagingConfig {

    /** Default local ports of the eight services; override with &lt;SERVICE&gt;_URL or messaging.endpoints.*. */
    public static final Map<String, Integer> PORTS = Map.of(
            "ms-customer", 9201, "ms-catalog", 9202, "ms-pricing", 9203, "ms-inventory", 9204,
            "ms-ordering", 9205, "ms-payment", 9206, "ms-fulfilment", 9207, "ms-notification", 9208);

    @Bean
    Subscriptions subscriptions(Environment env) {
        return new Subscriptions(env, PORTS);
    }

    @Bean
    EventPublisher eventPublisher(MessagingModel.Outbox outbox, Subscriptions subs, ObjectMapper json, ProbeClients probe) {
        return new EventPublisher(outbox, subs, json, probe.registry());
    }

    @Bean
    OutboxDispatcher outboxDispatcher(MessagingModel.Outbox outbox, Subscriptions subs, ProbeClients probe,
                                      @org.springframework.beans.factory.annotation.Value("${spring.application.name}") String self) {
        return new OutboxDispatcher(outbox, subs, probe, self);
    }

    @Bean
    EventInbox eventInbox(MessagingModel.Processed processed, List<EventInbox.Handler> handlers, ObjectMapper json) {
        return new EventInbox(processed, handlers, json);
    }

    /** Synchronous client for the few calls that must be answered before the request returns. */
    @Bean
    ServiceClients serviceClients(ProbeClients probe, Subscriptions subs, ObjectMapper json) {
        return new ServiceClients(probe, subs, json);
    }
}
