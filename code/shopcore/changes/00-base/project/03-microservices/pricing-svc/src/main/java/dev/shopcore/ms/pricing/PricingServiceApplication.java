package dev.shopcore.ms.pricing;

import dev.shopcore.messaging.MessagingConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/**
 * Pricing context: price list, promotions, coupons and tax rules behind ONE batched quote call.
 * The quote logic is the monolith's PricingService, moved here unchanged.
 */
@SpringBootApplication
@Import(MessagingConfig.class)
@EntityScan(basePackages = {"dev.shopcore.ms.pricing", "dev.shopcore.messaging"})
@EnableJpaRepositories(basePackages = {"dev.shopcore.ms.pricing", "dev.shopcore.messaging"}, considerNestedRepositories = true)
public class PricingServiceApplication {
    public static void main(String[] args) {
        SpringApplication.run(PricingServiceApplication.class, args);
    }
}
