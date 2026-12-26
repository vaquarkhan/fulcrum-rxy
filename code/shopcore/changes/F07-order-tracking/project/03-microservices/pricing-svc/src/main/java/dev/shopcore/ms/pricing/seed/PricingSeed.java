package dev.shopcore.ms.pricing.seed;

import dev.shopcore.ms.pricing.domain.PricingModel;
import dev.shopcore.ms.pricing.domain.PricingRepositories;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * This context's slice of the shared test population. Category ids 3 and 6 are the Kitchen and
 * Toys categories in the catalog seed (ids are assigned in the same order everywhere).
 */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class PricingSeed implements ApplicationRunner {
    static final String[] REGIONS = {"CA", "NY", "TX", "WA", "IL"};
    static final int VARIANTS = 900;

    private final PricingRepositories.Prices prices;
    private final PricingRepositories.Promotions promotions;
    private final PricingRepositories.Coupons coupons;
    private final PricingRepositories.TaxRules taxRules;

    PricingSeed(PricingRepositories.Prices prices, PricingRepositories.Promotions promotions,
                PricingRepositories.Coupons coupons, PricingRepositories.TaxRules taxRules) {
        this.prices = prices;
        this.promotions = promotions;
        this.coupons = coupons;
        this.taxRules = taxRules;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (prices.count() > 0) {
            return;
        }
        List<PricingModel.PriceEntry> list = new ArrayList<>();
        for (int n = 1; n <= VARIANTS; n++) {
            list.add(new PricingModel.PriceEntry(n, 499 + (n * 37L) % 9500));
        }
        prices.saveAll(list);
        promotions.save(PricingModel.Promotion.categoryPercent("Kitchen week 10%", 3, 10));
        promotions.save(PricingModel.Promotion.buyXGetY("Toys 2+1", 6, 2, 1));
        promotions.save(PricingModel.Promotion.cartThreshold("$10 off $100", 10_000, 1_000));
        coupons.save(new PricingModel.Coupon("SAVE10", 10, 10_000_000, null));
        coupons.save(new PricingModel.Coupon("WELCOME5", 5, 10_000_000, null));
        int[][] rates = {{82, 41, 0}, {88, 40, 0}, {62, 30, 0}, {65, 30, 0}, {63, 10, 0}};
        for (int r = 0; r < REGIONS.length; r++) {
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "STANDARD", rates[r][0]));
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "REDUCED", rates[r][1]));
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "EXEMPT", rates[r][2]));
        }
    }
}
