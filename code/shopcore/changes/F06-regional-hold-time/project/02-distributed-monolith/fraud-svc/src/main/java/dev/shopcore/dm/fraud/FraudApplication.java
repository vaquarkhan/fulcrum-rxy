package dev.shopcore.dm.fraud;

import dev.shopcore.platform.customer.Customer;
import dev.shopcore.platform.customer.CustomerRepositories;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.SharedRepositories;
import java.time.Duration;
import java.time.Instant;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class FraudApplication {
    public static void main(String[] args) {
        SpringApplication.run(FraudApplication.class, args);
    }
}

/**
 * Fraud rules, split out of payment. It reads the payments table directly through the shared
 * library: a "separate" service whose correctness depends on another service's table layout.
 */
@RestController
class FraudController {
    static final long MAX_SINGLE_PAYMENT_CENTS = 2_500_000;
    static final int MAX_PAYMENTS_PER_WINDOW = 500;
    static final Duration VELOCITY_WINDOW = Duration.ofMinutes(10);

    private final SharedRepositories.Payments payments;
    private final CustomerRepositories.Customers customers;

    FraudController(SharedRepositories.Payments payments, CustomerRepositories.Customers customers) {
        this.payments = payments;
        this.customers = customers;
    }

    @PostMapping("/fraud/check")
    @Transactional(readOnly = true)
    Dtos.FraudVerdict check(@RequestBody Dtos.FraudCheckRequest req) {
        if (req.cardToken().startsWith("tok_decline")) {
            return new Dtos.FraudVerdict(false, "card-declined");
        }
        if (req.amountCents() > 150_000 && customers.findById(req.customerId())
                .map(c -> c.getTier() == Customer.Tier.STANDARD).orElse(true)) {
            return new Dtos.FraudVerdict(false, "manual-review");   // F05
        }
        if (req.amountCents() > MAX_SINGLE_PAYMENT_CENTS) {
            return new Dtos.FraudVerdict(false, "amount-over-limit");
        }
        if (payments.countSince(req.customerId(), Instant.now().minus(VELOCITY_WINDOW)) >= MAX_PAYMENTS_PER_WINDOW) {
            return new Dtos.FraudVerdict(false, "velocity-limit");
        }
        return new Dtos.FraudVerdict(true, null);
    }
}
