package dev.shopcore.ms.fulfilment.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.fulfilment.app.FulfilmentService;
import org.springframework.stereotype.Component;

/** Shipments are opened from OrderPlaced and cancelled from OrderCancelled. */
final class FulfilmentEventHandlers {
    private FulfilmentEventHandlers() {
    }

    @Component
    static class OnOrderPlaced implements EventInbox.Handler {
        private final FulfilmentService fulfilment;

        OnOrderPlaced(FulfilmentService fulfilment) {
            this.fulfilment = fulfilment;
        }

        @Override
        public String type() {
            return "OrderPlaced";
        }

        @Override
        public void handle(JsonNode p) {
            fulfilment.allocate(p);
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final FulfilmentService fulfilment;

        OnOrderCancelled(FulfilmentService fulfilment) {
            this.fulfilment = fulfilment;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            fulfilment.cancel(p.path("orderRef").asText());
        }
    }
}
