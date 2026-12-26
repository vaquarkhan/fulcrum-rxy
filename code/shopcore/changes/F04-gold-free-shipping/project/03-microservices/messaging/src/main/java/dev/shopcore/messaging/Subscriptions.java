package dev.shopcore.messaging;

import java.util.Arrays;
import java.util.List;
import java.util.Map;
import org.springframework.core.env.Environment;

/**
 * Who receives which event, from configuration:
 *   messaging.subscribers.OrderPlaced=ms-customer,ms-fulfilment
 *   messaging.endpoints.ms-customer=http://127.0.0.1:9201      (or env MS_CUSTOMER_URL)
 */
public class Subscriptions {
    private final Environment env;
    private final Map<String, Integer> defaultPorts;

    Subscriptions(Environment env, Map<String, Integer> defaultPorts) {
        this.env = env;
        this.defaultPorts = defaultPorts;
    }

    public List<String> subscribersOf(String type) {
        String v = env.getProperty("messaging.subscribers." + type, "");
        return Arrays.stream(v.split(",")).map(String::trim).filter(s -> !s.isEmpty()).toList();
    }

    public String endpoint(String service) {
        String fromEnv = System.getenv(service.toUpperCase().replace('-', '_') + "_URL");
        if (fromEnv != null && !fromEnv.isBlank()) {
            return fromEnv;
        }
        String configured = env.getProperty("messaging.endpoints." + service);
        if (configured != null) {
            return configured;
        }
        Integer port = defaultPorts.get(service);
        if (port == null) {
            throw new IllegalStateException("no endpoint configured for " + service);
        }
        return "http://127.0.0.1:" + port;
    }
}
