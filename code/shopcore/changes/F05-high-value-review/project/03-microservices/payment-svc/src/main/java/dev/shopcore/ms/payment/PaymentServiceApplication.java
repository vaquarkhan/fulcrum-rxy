package dev.shopcore.ms.payment;

import dev.shopcore.messaging.MessagingConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/** Payment context: authorization with fraud rules (sync), capture and refund (events). */
@SpringBootApplication
@Import(MessagingConfig.class)
@EntityScan(basePackages = {"dev.shopcore.ms.payment", "dev.shopcore.messaging"})
@EnableJpaRepositories(basePackages = {"dev.shopcore.ms.payment", "dev.shopcore.messaging"}, considerNestedRepositories = true)
public class PaymentServiceApplication {
    public static void main(String[] args) {
        SpringApplication.run(PaymentServiceApplication.class, args);
    }
}
