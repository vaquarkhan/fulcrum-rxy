package dev.shopcore.dm.promotion;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.pricing.PricingModel;
import dev.shopcore.platform.pricing.PricingRepositories;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class PromotionApplication {
    public static void main(String[] args) {
        SpringApplication.run(PromotionApplication.class, args);
    }
}

/** Promotions and coupons, split out of pricing into their own service. */
@RestController
class PromotionController {
    private final PricingRepositories.Promotions promotions;
    private final PricingRepositories.Coupons coupons;

    PromotionController(PricingRepositories.Promotions promotions, PricingRepositories.Coupons coupons) {
        this.promotions = promotions;
        this.coupons = coupons;
    }

    /** Line-level promotions for ONE line; checkout calls this once per cart line. */
    @PostMapping("/promotions/line")
    @Transactional(readOnly = true)
    Dtos.LineDiscount line(@RequestBody Dtos.LineDiscountRequest req) {
        Instant now = Instant.now();
        long gross = req.unitCents() * req.qty();
        long discount = 0;
        List<String> applied = new ArrayList<>();
        for (PricingModel.Promotion p : promotions.findByActiveTrue()) {
            if (!p.liveAt(now) || p.getCategoryId() == null || p.getCategoryId() != req.categoryId()) {
                continue;
            }
            long d = switch (p.getType()) {
                case CATEGORY_PERCENT -> gross * p.getPercentOff() / 100;
                case BUY_X_GET_Y -> (long) (req.qty() / (p.getBuyQty() + p.getFreeQty())) * p.getFreeQty() * req.unitCents();
                case CART_THRESHOLD -> 0;
            };
            if (d > 0) {
                discount += d;
                applied.add(p.getName());
            }
        }
        return new Dtos.LineDiscount(Math.min(discount, gross), applied);
    }

    /** Cart-level: threshold promotion, then loyalty, then coupon, each on what is left. */
    @PostMapping("/promotions/cart")
    @Transactional(readOnly = true)
    Dtos.CartDiscount cart(@RequestBody Dtos.CartDiscountRequest req) {
        Instant now = Instant.now();
        long base = req.afterLineDiscountsCents();
        long discount = 0;
        List<String> applied = new ArrayList<>();
        for (PricingModel.Promotion p : promotions.findByActiveTrue()) {
            if (p.liveAt(now) && p.getType() == PricingModel.PromotionType.CART_THRESHOLD && base >= p.getThresholdCents()) {
                discount += p.getDiscountCents();
                applied.add(p.getName());
            }
        }
        if (req.loyaltyPercent() > 0) {
            discount += (base - discount) * req.loyaltyPercent() / 100;
            applied.add("loyalty " + req.loyaltyPercent() + "%");
        }
        String code = null;
        if (req.couponCode() != null && !req.couponCode().isBlank()) {
            PricingModel.Coupon c = coupons.findById(req.couponCode().trim().toUpperCase()).filter(x -> x.usableAt(now))
                    .orElseThrow(() -> new Errors.BusinessRule("coupon-invalid", "coupon is not valid"));
            discount += (base - discount) * c.getPercentOff() / 100;
            applied.add("coupon " + c.getCode());
            code = c.getCode();
        }
        return new Dtos.CartDiscount(Math.min(discount, base), applied, code);
    }

    @PostMapping("/coupons/{code}/redeem")
    @Transactional
    void redeem(@PathVariable String code) {
        if (coupons.incrementUse(code) == 0) {
            throw new Errors.BusinessRule("coupon-invalid", "coupon is not valid");
        }
    }

    @PostMapping("/coupons/{code}/release")
    @Transactional
    void release(@PathVariable String code) {
        coupons.decrementUse(code);
    }
}
