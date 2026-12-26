package dev.shopcore.ms.catalog;

import dev.shopcore.messaging.MessagingConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;

/** Catalog context: products, variants, categories. Publishes VariantUpserted. */
@SpringBootApplication
@Import(MessagingConfig.class)
@EntityScan(basePackages = {"dev.shopcore.ms.catalog", "dev.shopcore.messaging"})
@EnableJpaRepositories(basePackages = {"dev.shopcore.ms.catalog", "dev.shopcore.messaging"}, considerNestedRepositories = true)
public class CatalogServiceApplication {
    public static void main(String[] args) {
        SpringApplication.run(CatalogServiceApplication.class, args);
    }
}
