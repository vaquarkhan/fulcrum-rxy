package dev.shopcore.ms.customer.seed;

import dev.shopcore.ms.customer.domain.Address;
import dev.shopcore.ms.customer.domain.Customer;
import dev.shopcore.ms.customer.domain.CustomerRepositories;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** This context's slice of the shared test population (same ids and values as the monolith seed). */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class CustomerSeed implements ApplicationRunner {
    static final String[] REGIONS = {"CA", "NY", "TX", "WA", "IL"};
    static final int CUSTOMERS = 1000;

    private final CustomerRepositories.Customers customers;
    private final CustomerRepositories.Addresses addresses;

    CustomerSeed(CustomerRepositories.Customers customers, CustomerRepositories.Addresses addresses) {
        this.customers = customers;
        this.addresses = addresses;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (customers.count() > 0) {
            return;
        }
        for (int i = 1; i <= CUSTOMERS; i++) {
            Customer c = new Customer(String.format("customer%04d@example.test", i), "Customer " + i);
            c.seedLifetimePoints(i % 10 == 0 ? 6_000 : i % 10 == 5 ? 1_500 : 0);
            customers.save(c);
            addresses.save(new Address(c, i + " Main St", "City" + (i % 40), REGIONS[i % REGIONS.length],
                    String.format("%05d", 10_000 + i), true));
        }
    }
}
