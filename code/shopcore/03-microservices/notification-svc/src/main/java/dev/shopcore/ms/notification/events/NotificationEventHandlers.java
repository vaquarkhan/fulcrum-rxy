package dev.shopcore.ms.notification.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.notification.app.NotificationService;
import java.util.Map;
import org.springframework.stereotype.Component;

final class NotificationEventHandlers {
    private NotificationEventHandlers() {
    }

    @Component
    static class OnCustomerUpserted implements EventInbox.Handler {
        private final NotificationService service;

        OnCustomerUpserted(NotificationService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "CustomerUpserted";
        }

        @Override
        public void handle(JsonNode p) {
            service.upsertContact(p);
        }
    }

    @Component
    static class OnOrderPlaced implements EventInbox.Handler {
        private final NotificationService service;

        OnOrderPlaced(NotificationService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "OrderPlaced";
        }

        @Override
        public void handle(JsonNode p) {
            service.send(p.path("customerId").asLong(), "order-confirmed", Map.of("ref", p.path("orderRef").asText(),
                    "total", NotificationService.money(p.path("totalCents").asLong()), "eta", p.path("etaDays").asText()));
        }
    }

    @Component
    static class OnShipmentShipped implements EventInbox.Handler {
        private final NotificationService service;

        OnShipmentShipped(NotificationService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "ShipmentShipped";
        }

        @Override
        public void handle(JsonNode p) {
            service.send(p.path("customerId").asLong(), "order-shipped", Map.of("ref", p.path("orderRef").asText(),
                    "tracking", p.path("trackingNo").asText()));
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final NotificationService service;

        OnOrderCancelled(NotificationService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            service.send(p.path("customerId").asLong(), "order-cancelled", Map.of("ref", p.path("orderRef").asText(),
                    "total", NotificationService.money(p.path("refundCents").asLong())));
        }
    }
}
