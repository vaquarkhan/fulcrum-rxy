package dev.shopcore.ms.payment.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.payment.app.PaymentService;
import org.springframework.stereotype.Component;

/** Capture when the parcel ships; void or refund when the order is cancelled. */
final class PaymentEventHandlers {
    private PaymentEventHandlers() {
    }

    @Component
    static class OnShipmentShipped implements EventInbox.Handler {
        private final PaymentService payments;

        OnShipmentShipped(PaymentService payments) {
            this.payments = payments;
        }

        @Override
        public String type() {
            return "ShipmentShipped";
        }

        @Override
        public void handle(JsonNode p) {
            payments.capture(p.path("orderRef").asText());
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final PaymentService payments;

        OnOrderCancelled(PaymentService payments) {
            this.payments = payments;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            payments.refund(p.path("orderRef").asText());
        }
    }
}
