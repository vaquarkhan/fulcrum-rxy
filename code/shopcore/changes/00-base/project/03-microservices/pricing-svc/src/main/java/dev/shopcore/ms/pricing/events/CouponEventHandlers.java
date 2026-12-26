package dev.shopcore.ms.pricing.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.pricing.app.PricingService;
import org.springframework.stereotype.Component;

/**
 * Coupon use is counted when the order is placed and given back when it is cancelled. The quote
 * already validated the coupon; counting it later is an accepted, bounded inconsistency.
 */
final class CouponEventHandlers {
    private CouponEventHandlers() {
    }

    @Component
    static class OnOrderPlaced implements EventInbox.Handler {
        private final PricingService pricing;

        OnOrderPlaced(PricingService pricing) {
            this.pricing = pricing;
        }

        @Override
        public String type() {
            return "OrderPlaced";
        }

        @Override
        public void handle(JsonNode p) {
            String code = p.path("couponCode").asText("");
            if (!code.isEmpty() && !"null".equals(code)) {
                pricing.redeemCoupon(code);
            }
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final PricingService pricing;

        OnOrderCancelled(PricingService pricing) {
            this.pricing = pricing;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            String code = p.path("couponCode").asText("");
            if (!code.isEmpty() && !"null".equals(code)) {
                pricing.releaseCoupon(code);
            }
        }
    }
}
