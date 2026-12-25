package dev.shopcore.ms.customer.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.customer.app.CustomerService;
import org.springframework.stereotype.Component;

/** Loyalty reacts to orders after the fact; checkout never waits for it. */
final class OrderEventHandlers {
    private OrderEventHandlers() {
    }

    @Component
    static class OnOrderPlaced implements EventInbox.Handler {
        private final CustomerService customers;

        OnOrderPlaced(CustomerService customers) {
            this.customers = customers;
        }

        @Override
        public String type() {
            return "OrderPlaced";
        }

        @Override
        public void handle(JsonNode p) {
            customers.earn(p.path("customerId").asLong(), p.path("totalCents").asLong());
        }
    }

    @Component
    static class OnOrderCancelled implements EventInbox.Handler {
        private final CustomerService customers;

        OnOrderCancelled(CustomerService customers) {
            this.customers = customers;
        }

        @Override
        public String type() {
            return "OrderCancelled";
        }

        @Override
        public void handle(JsonNode p) {
            customers.reverse(p.path("customerId").asLong(), p.path("refundCents").asLong());
        }
    }
}
