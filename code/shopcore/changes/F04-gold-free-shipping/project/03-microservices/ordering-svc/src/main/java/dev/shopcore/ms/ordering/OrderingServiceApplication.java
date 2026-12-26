package dev.shopcore.ms.ordering;

import dev.shopcore.messaging.MessagingConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/**
 * Ordering context: cart, checkout and orders, the entry point for shoppers. Keeps read-only
 * copies of customer, variant and rate-card data, so a checkout waits for only three batched
 * calls: price quote, stock reservation and payment authorization.
 */
@SpringBootApplication
@Import(MessagingConfig.class)
@EntityScan(basePackages = {"dev.shopcore.ms.ordering", "dev.shopcore.messaging"})
@EnableJpaRepositories(basePackages = {"dev.shopcore.ms.ordering", "dev.shopcore.messaging"}, considerNestedRepositories = true)
public class OrderingServiceApplication {
    public static void main(String[] args) {
        SpringApplication.run(OrderingServiceApplication.class, args);
    }
}
