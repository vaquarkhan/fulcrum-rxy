package dev.shopcore.ms.pricing.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import jakarta.persistence.Version;
import java.time.Instant;

/** Entities of the pricing context. */
public final class PricingModel {
    private PricingModel() {
    }

    /** List price of one variant. */
    @Entity(name = "PriceEntry")
    @Table(name = "price_entries")
    public static class PriceEntry {
        @Id
        private Long variantId;
        private long listPriceCents;
        @Column(nullable = false, length = 3)
        private String currency = "USD";

        protected PriceEntry() {
        }

        public PriceEntry(long variantId, long listPriceCents) {
            this.variantId = variantId;
            this.listPriceCents = listPriceCents;
        }

        public Long getVariantId() {
            return variantId;
        }

        public long getListPriceCents() {
            return listPriceCents;
        }

        public void reprice(long cents) {
            listPriceCents = cents;
        }
    }

    public enum PromotionType {
        /** percentOff on every line in categoryId */
        CATEGORY_PERCENT,
        /** in categoryId, for every buyQty + freeQty units of one variant, freeQty are free */
        BUY_X_GET_Y,
        /** a fixed discountCents once the cart subtotal reaches thresholdCents */
        CART_THRESHOLD
    }

    @Entity(name = "Promotion")
    @Table(name = "promotions")
    public static class Promotion {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, length = 80)
        private String name;
        @Enumerated(EnumType.STRING)
        @Column(nullable = false, length = 20)
        private PromotionType type;
        private Long categoryId;
        private int percentOff;
        private int buyQty;
        private int freeQty;
        private long thresholdCents;
        private long discountCents;
        private boolean active = true;
        private Instant startsAt;
        private Instant endsAt;

        protected Promotion() {
        }

        public static Promotion categoryPercent(String name, long categoryId, int percentOff) {
            Promotion p = new Promotion();
            p.name = name;
            p.type = PromotionType.CATEGORY_PERCENT;
            p.categoryId = categoryId;
            p.percentOff = percentOff;
            return p;
        }

        public static Promotion buyXGetY(String name, long categoryId, int buy, int free) {
            Promotion p = new Promotion();
            p.name = name;
            p.type = PromotionType.BUY_X_GET_Y;
            p.categoryId = categoryId;
            p.buyQty = buy;
            p.freeQty = free;
            return p;
        }

        public static Promotion cartThreshold(String name, long thresholdCents, long discountCents) {
            Promotion p = new Promotion();
            p.name = name;
            p.type = PromotionType.CART_THRESHOLD;
            p.thresholdCents = thresholdCents;
            p.discountCents = discountCents;
            return p;
        }

        public boolean liveAt(Instant now) {
            return active && (startsAt == null || !now.isBefore(startsAt)) && (endsAt == null || now.isBefore(endsAt));
        }

        public Long getId() {
            return id;
        }

        public String getName() {
            return name;
        }

        public PromotionType getType() {
            return type;
        }

        public Long getCategoryId() {
            return categoryId;
        }

        public int getPercentOff() {
            return percentOff;
        }

        public int getBuyQty() {
            return buyQty;
        }

        public int getFreeQty() {
            return freeQty;
        }

        public long getThresholdCents() {
            return thresholdCents;
        }

        public long getDiscountCents() {
            return discountCents;
        }
    }

    @Entity(name = "Coupon")
    @Table(name = "coupons")
    public static class Coupon {
        @Id
        @Column(length = 20)
        private String code;
        private int percentOff;
        private int maxUses;
        private int used;
        private Instant expiresAt;
        @Version
        private long version;

        protected Coupon() {
        }

        public Coupon(String code, int percentOff, int maxUses, Instant expiresAt) {
            this.code = code;
            this.percentOff = percentOff;
            this.maxUses = maxUses;
            this.expiresAt = expiresAt;
        }

        public boolean usableAt(Instant now) {
            return used < maxUses && (expiresAt == null || now.isBefore(expiresAt));
        }

        public void redeem() {
            used++;
        }

        public void unredeem() {
            used = Math.max(0, used - 1);
        }

        public String getCode() {
            return code;
        }

        public int getPercentOff() {
            return percentOff;
        }
    }

    /** Sales tax per region and tax class, in permille (82 = 8.2%). */
    @Entity(name = "TaxRule")
    @Table(name = "tax_rules", uniqueConstraints = @UniqueConstraint(columnNames = {"region", "tax_class"}))
    public static class TaxRule {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, length = 2)
        private String region;
        @Column(nullable = false, length = 10)
        private String taxClass;
        private int ratePermille;
        /** F02: a tax holiday; the rate is 0 between these instants. */
        private Instant holidayFrom;
        private Instant holidayTo;

        protected TaxRule() {
        }

        public TaxRule(String region, String taxClass, int ratePermille) {
            this.region = region;
            this.taxClass = taxClass;
            this.ratePermille = ratePermille;
        }

        public int rateAt(Instant now) {
            boolean holiday = holidayFrom != null && holidayTo != null && !now.isBefore(holidayFrom) && now.isBefore(holidayTo);
            return holiday ? 0 : ratePermille;
        }

        public void scheduleHoliday(Instant from, Instant to) {
            holidayFrom = from;
            holidayTo = to;
        }

        public String getRegion() {
            return region;
        }

        public String getTaxClass() {
            return taxClass;
        }

        public int getRatePermille() {
            return ratePermille;
        }
    }
}
