package dev.shopcore.ms.customer;

import dev.shopcore.messaging.MessagingConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/** Customer context: accounts, addresses and loyalty. Owns its data; publishes CustomerUpserted. */
@SpringBootApplication
@Import(MessagingConfig.class)
@EntityScan(basePackages = {"dev.shopcore.ms.customer", "dev.shopcore.messaging"})
@EnableJpaRepositories(basePackages = {"dev.shopcore.ms.customer", "dev.shopcore.messaging"}, considerNestedRepositories = true)
public class CustomerServiceApplication {
    public static void main(String[] args) {
        SpringApplication.run(CustomerServiceApplication.class, args);
    }
}
