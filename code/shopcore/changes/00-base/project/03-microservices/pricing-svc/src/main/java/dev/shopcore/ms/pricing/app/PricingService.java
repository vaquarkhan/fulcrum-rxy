package dev.shopcore.ms.pricing.app;

import dev.shopcore.ms.pricing.domain.*;
import dev.shopcore.messaging.Problems;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Prices a cart: list price, line promotions, cart promotions, loyalty discount, coupon, then
 * sales tax on what is left. All money is in cents; rounding is half-down per line.
 */
@Service
public class PricingService {

    public record QuoteLine(long variantId, long categoryId, String taxClass, int qty) {
    }

    public record QuoteRequest(String region, int loyaltyPercent, String couponCode, List<QuoteLine> lines) {
    }

    public record PricedLine(long variantId, int qty, long unitCents, long grossCents, long discountCents,
                             long taxCents, long netCents) {
    }

    public record Quote(List<PricedLine> lines, long subtotalCents, long discountCents, long taxCents,
                        long totalCents, List<String> applied, String couponCode) {
    }

    private final PricingRepositories.Prices prices;
    private final PricingRepositories.Promotions promotions;
    private final PricingRepositories.Coupons coupons;
    private final PricingRepositories.TaxRules taxRules;

    PricingService(PricingRepositories.Prices prices, PricingRepositories.Promotions promotions,
                   PricingRepositories.Coupons coupons, PricingRepositories.TaxRules taxRules) {
        this.prices = prices;
        this.promotions = promotions;
        this.coupons = coupons;
        this.taxRules = taxRules;
    }

    @Transactional(readOnly = true)
    public Quote quote(QuoteRequest req) {
        if (req.lines().isEmpty()) {
            throw Problems.Problem.rule("empty-quote", "nothing to price");
        }
        Instant now = Instant.now();
        Map<Long, Long> unit = prices.findByVariantIdIn(req.lines().stream().map(QuoteLine::variantId).toList()).stream()
                .collect(Collectors.toMap(PricingModel.PriceEntry::getVariantId, PricingModel.PriceEntry::getListPriceCents));
        List<PricingModel.Promotion> live = promotions.findByActiveTrue().stream().filter(p -> p.liveAt(now)).toList();
        Map<String, Integer> taxByClass = taxRules.findByRegion(req.region()).stream()
                .collect(Collectors.toMap(PricingModel.TaxRule::getTaxClass, PricingModel.TaxRule::getRatePermille));
        List<String> applied = new ArrayList<>();

        // 1. list price and line-level promotions
        long[] gross = new long[req.lines().size()];
        long[] lineDiscount = new long[req.lines().size()];
        for (int i = 0; i < req.lines().size(); i++) {
            QuoteLine l = req.lines().get(i);
            Long u = unit.get(l.variantId());
            if (u == null) {
                throw Problems.Problem.rule("no-price", "variant " + l.variantId() + " has no price");
            }
            gross[i] = u * l.qty();
            for (PricingModel.Promotion p : live) {
                if (p.getCategoryId() == null || p.getCategoryId() != l.categoryId()) {
                    continue;
                }
                long d = switch (p.getType()) {
                    case CATEGORY_PERCENT -> gross[i] * p.getPercentOff() / 100;
                    case BUY_X_GET_Y -> (long) (l.qty() / (p.getBuyQty() + p.getFreeQty())) * p.getFreeQty() * u;
                    case CART_THRESHOLD -> 0;
                };
                if (d > 0) {
                    lineDiscount[i] += d;
                    applied.add(p.getName());
                }
            }
            lineDiscount[i] = Math.min(lineDiscount[i], gross[i]);
        }
        long subtotal = sum(gross);
        long afterLines = subtotal - sum(lineDiscount);

        // 2. cart-level: threshold promotion, loyalty, coupon (each on what is left)
        long cartDiscount = 0;
        for (PricingModel.Promotion p : live) {
            if (p.getType() == PricingModel.PromotionType.CART_THRESHOLD && afterLines >= p.getThresholdCents()) {
                cartDiscount += p.getDiscountCents();
                applied.add(p.getName());
            }
        }
        if (req.loyaltyPercent() > 0) {
            cartDiscount += (afterLines - cartDiscount) * req.loyaltyPercent() / 100;
            applied.add("loyalty " + req.loyaltyPercent() + "%");
        }
        String coupon = null;
        if (req.couponCode() != null && !req.couponCode().isBlank()) {
            PricingModel.Coupon c = coupons.findById(req.couponCode().trim().toUpperCase())
                    .filter(x -> x.usableAt(now))
                    .orElseThrow(() -> Problems.Problem.rule("coupon-invalid", "coupon is not valid"));
            cartDiscount += (afterLines - cartDiscount) * c.getPercentOff() / 100;
            applied.add("coupon " + c.getCode());
            coupon = c.getCode();
        }
        cartDiscount = Math.min(cartDiscount, afterLines);

        // 3. spread the cart discount over lines (for tax), then tax each line
        List<PricedLine> out = new ArrayList<>();
        long allocated = 0;
        long totalTax = 0;
        for (int i = 0; i < req.lines().size(); i++) {
            QuoteLine l = req.lines().get(i);
            long lineAfter = gross[i] - lineDiscount[i];
            long share = i == req.lines().size() - 1 ? cartDiscount - allocated
                    : afterLines == 0 ? 0 : cartDiscount * lineAfter / afterLines;
            allocated += share;
            long net = lineAfter - share;
            int rate = taxByClass.getOrDefault(l.taxClass(), 0);
            long tax = net * rate / 1000;
            totalTax += tax;
            out.add(new PricedLine(l.variantId(), l.qty(), unit.get(l.variantId()), gross[i], lineDiscount[i] + share, tax, net + tax));
        }
        long discount = sum(lineDiscount) + cartDiscount;
        return new Quote(out, subtotal, discount, totalTax, subtotal - discount + totalTax, applied, coupon);
    }

    /** Counts one use of the coupon; called inside the checkout transaction. */
    @Transactional
    public void redeemCoupon(String code) {
        if (coupons.incrementUse(code) == 0) {
            throw Problems.Problem.rule("coupon-invalid", "coupon is not valid");
        }
    }

    @Transactional
    public void releaseCoupon(String code) {
        coupons.decrementUse(code);
    }

    @Transactional(readOnly = true)
    public Map<Long, Long> listPrices(List<Long> variantIds) {
        return prices.findByVariantIdIn(variantIds).stream()
                .collect(Collectors.toMap(PricingModel.PriceEntry::getVariantId, PricingModel.PriceEntry::getListPriceCents,
                        (a, b) -> a, HashMap::new));
    }

    private static long sum(long[] v) {
        long s = 0;
        for (long x : v) {
            s += x;
        }
        return s;
    }
}
