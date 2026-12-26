package dev.shopcore.dm.price;

import dev.shopcore.platform.common.Errors;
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
public class PriceApplication {
    public static void main(String[] args) {
        SpringApplication.run(PriceApplication.class, args);
    }
}

@RestController
class PriceController {
    private final PricingRepositories.Prices prices;

    PriceController(PricingRepositories.Prices prices) {
        this.prices = prices;
    }

    @GetMapping("/prices/{variantId}")
    @Transactional(readOnly = true)
    Dtos.PriceInfo price(@PathVariable long variantId) {
        return prices.findById(variantId)
                .map(p -> new Dtos.PriceInfo(p.getVariantId(), p.getListPriceCents()))
                .orElseThrow(() -> new Errors.BusinessRule("no-price", "variant " + variantId + " has no price"));
    }
}
