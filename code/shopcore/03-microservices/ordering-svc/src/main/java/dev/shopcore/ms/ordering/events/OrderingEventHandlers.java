package dev.shopcore.ms.ordering.events;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventInbox;
import dev.shopcore.ms.ordering.app.OrderService;
import dev.shopcore.ms.ordering.app.ReplicaService;
import org.springframework.stereotype.Component;

/** Keeps the local copies current and follows the shipment. */
final class OrderingEventHandlers {
    private OrderingEventHandlers() {
    }

    @Component
    static class OnCustomerUpserted implements EventInbox.Handler {
        private final ReplicaService replicas;

        OnCustomerUpserted(ReplicaService replicas) {
            this.replicas = replicas;
        }

        @Override
        public String type() {
            return "CustomerUpserted";
        }

        @Override
        public void handle(JsonNode p) {
            replicas.upsertCustomer(p);
        }
    }

    @Component
    static class OnVariantUpserted implements EventInbox.Handler {
        private final ReplicaService replicas;

        OnVariantUpserted(ReplicaService replicas) {
            this.replicas = replicas;
        }

        @Override
        public String type() {
            return "VariantUpserted";
        }

        @Override
        public void handle(JsonNode p) {
            replicas.upsertVariant(p);
        }
    }

    @Component
    static class OnRateCardPublished implements EventInbox.Handler {
        private final ReplicaService replicas;

        OnRateCardPublished(ReplicaService replicas) {
            this.replicas = replicas;
        }

        @Override
        public String type() {
            return "RateCardPublished";
        }

        @Override
        public void handle(JsonNode p) {
            replicas.replaceRateCard(p.path("carriers"));
        }
    }

    @Component
    static class OnShipmentShipped implements EventInbox.Handler {
        private final OrderService orders;

        OnShipmentShipped(OrderService orders) {
            this.orders = orders;
        }

        @Override
        public String type() {
            return "ShipmentShipped";
        }

        @Override
        public void handle(JsonNode p) {
            orders.markShipped(p.path("orderRef").asText(), p.path("trackingNo").asText());
        }
    }
}
