package dev.shopcore.monolith;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * ShopCore as a modular monolith: nine bounded contexts (customer, catalog, pricing, inventory,
 * cart, ordering, payment, fulfilment, notification) as packages in one process, sharing one
 * database and one transaction for checkout.
 */
@SpringBootApplication
@EnableScheduling
@EnableJpaRepositories(considerNestedRepositories = true)
public class ShopCoreApplication {
    public static void main(String[] args) {
        SpringApplication.run(ShopCoreApplication.class, args);
    }
}
