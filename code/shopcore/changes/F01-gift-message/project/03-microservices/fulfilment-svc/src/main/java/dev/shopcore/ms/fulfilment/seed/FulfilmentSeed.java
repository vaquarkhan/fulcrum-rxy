package dev.shopcore.ms.fulfilment.seed;

import dev.shopcore.ms.fulfilment.app.FulfilmentService;
import dev.shopcore.ms.fulfilment.domain.FulfilmentModel;
import java.util.List;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** This context's slice of the shared test population (same carriers as the monolith seed). */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class FulfilmentSeed implements ApplicationRunner {
    private final FulfilmentService.Carriers carriers;

    FulfilmentSeed(FulfilmentService.Carriers carriers) {
        this.carriers = carriers;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (carriers.count() > 0) {
            return;
        }
        carriers.saveAll(List.of(
                new FulfilmentModel.Carrier("UPS-G", "UPS Ground", 599, 120, 1400, 3),
                new FulfilmentModel.Carrier("FDX-E", "FedEx Express", 999, 150, 1250, 1),
                new FulfilmentModel.Carrier("USPS-P", "USPS Priority", 499, 180, 1600, 2)));
    }
}
