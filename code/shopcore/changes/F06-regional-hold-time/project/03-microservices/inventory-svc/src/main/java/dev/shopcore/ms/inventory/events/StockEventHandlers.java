package dev.shopcore.ms.inventory.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.inventory.app.InventoryService;
import org.springframework.stereotype.Component;

/** Stock leaves the shelf when fulfilment ships, and is freed when ordering cancels. */
final class StockEventHandlers {
    private StockEventHandlers() {
    }

    @Component
    static class OnShipmentShipped implements EventInbox.Handler {
        private final InventoryService inventory;

        OnShipmentShipped(InventoryService inventory) {
            this.inventory = inventory;
        }

        @Override
        public String type() {
            return "ShipmentShipped";
        }

        @Override
        public void handle(JsonNode p) {
            inventory.commit(p.path("orderRef").asText());
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final InventoryService inventory;

        OnOrderCancelled(InventoryService inventory) {
            this.inventory = inventory;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            inventory.release(p.path("orderRef").asText());
        }
    }
}
