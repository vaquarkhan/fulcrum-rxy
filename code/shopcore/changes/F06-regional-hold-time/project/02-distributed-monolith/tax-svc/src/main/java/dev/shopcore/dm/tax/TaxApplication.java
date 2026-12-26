package dev.shopcore.dm.tax;

import dev.shopcore.platform.pricing.PricingModel;
import dev.shopcore.platform.pricing.PricingRepositories;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class TaxApplication {
    public static void main(String[] args) {
        SpringApplication.run(TaxApplication.class, args);
    }
}

@RestController
class TaxController {
    private final PricingRepositories.TaxRules rules;

    TaxController(PricingRepositories.TaxRules rules) {
        this.rules = rules;
    }

    /** Rate for one region and tax class; checkout calls this once per cart line. */
    @GetMapping("/tax/{region}/{taxClass}")
    @Transactional(readOnly = true)
    Dtos.TaxRate rate(@PathVariable String region, @PathVariable String taxClass) {
        int permille = rules.findByRegion(region.toUpperCase()).stream()
                .filter(r -> r.getTaxClass().equals(taxClass))
                .mapToInt(r -> r.rateAt(java.time.Instant.now())).findFirst().orElse(0);
        return new Dtos.TaxRate(region.toUpperCase(), taxClass, permille);
    }
}
