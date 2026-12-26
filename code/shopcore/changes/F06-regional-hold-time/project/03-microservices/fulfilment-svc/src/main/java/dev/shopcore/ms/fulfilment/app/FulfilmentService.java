package dev.shopcore.ms.fulfilment.app;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.EventPublisher;
import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.fulfilment.domain.FulfilmentModel;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class FulfilmentService {

    public interface Carriers extends JpaRepository<FulfilmentModel.Carrier, String> {
    }

    public interface Shipments extends JpaRepository<FulfilmentModel.Shipment, Long> {
        List<FulfilmentModel.Shipment> findByOrderRefOrderById(String orderRef);
    }

    /** Rate card entry other contexts may copy (published as RateCardPublished). */
    public record RateCardEntry(String code, String name, long baseCents, long perKgCents, int zone2Permille, int baseDays,
                                int fuelSurchargePercent) {
    }

    public record ShipmentShipped(String orderRef, long customerId, String trackingNo) {
    }

    private final Carriers carriers;
    private final Shipments shipments;
    private final EventPublisher events;

    FulfilmentService(Carriers carriers, Shipments shipments, EventPublisher events) {
        this.carriers = carriers;
        this.shipments = shipments;
        this.events = events;
    }

    @Transactional(readOnly = true)
    public List<RateCardEntry> rateCard() {
        return carriers.findAll().stream().map(FulfilmentService::entry).toList();
    }

    /** Changes a carrier's prices and tells ordering, which prices shipping from its copy. */
    @Transactional
    public RateCardEntry reprice(String code, long baseCents, long perKgCents) {
        FulfilmentModel.Carrier old = carriers.findById(code).orElseThrow(() -> Problems.Problem.notFound("carrier", code));
        RateCardEntry e = entry(old);
        FulfilmentModel.Carrier updated = new FulfilmentModel.Carrier(e.code(), e.name(), baseCents, perKgCents,
                e.zone2Permille(), e.baseDays());
        carriers.save(updated);
        events.publish("RateCardPublished", Map.of("carriers", rateCard()));
        return entry(updated);
    }

    /** OrderPlaced: open one shipment per warehouse that holds the stock. */
    @Transactional
    public void allocate(JsonNode order) {
        String ref = order.path("orderRef").asText();
        if (!shipments.findByOrderRefOrderById(ref).isEmpty()) {
            return;                                        // already allocated
        }
        String toRegion = order.path("toRegion").asText();
        String carrierCode = order.path("carrierCode").asText();
        FulfilmentModel.Carrier carrier = carriers.findById(carrierCode)
                .orElseThrow(() -> Problems.Problem.notFound("carrier", carrierCode));
        Map<Long, int[]> byWarehouse = new LinkedHashMap<>();
        Map<Long, String> regionOf = new LinkedHashMap<>();
        for (JsonNode a : order.path("allocations")) {
            long w = a.path("warehouseId").asLong();
            int[] acc = byWarehouse.computeIfAbsent(w, k -> new int[2]);
            acc[0] += a.path("qty").asInt();
            acc[1] += a.path("qty").asInt() * a.path("unitWeightGrams").asInt();
            regionOf.put(w, a.path("warehouseRegion").asText());
        }
        byWarehouse.forEach((w, acc) -> shipments.save(new FulfilmentModel.Shipment(ref, w, carrierCode, acc[0], acc[1],
                carrier.etaDays(regionOf.get(w).equals(toRegion) ? 1 : 2))));
    }

    /** Warehouse hand-over. Inventory, payment, ordering and notification react to the event. */
    @Transactional
    public List<FulfilmentModel.Shipment> ship(String ref, long customerId) {
        List<FulfilmentModel.Shipment> list = shipments.findByOrderRefOrderById(ref);
        if (list.isEmpty()) {
            throw Problems.Problem.notFound("shipments for order", ref);
        }
        String tracking = null;
        for (FulfilmentModel.Shipment s : list) {
            tracking = "1Z" + Long.toString(ThreadLocalRandom.current().nextLong(1L << 40, 1L << 48), 36).toUpperCase();
            s.ship(tracking);
        }
        events.publish("ShipmentShipped", new ShipmentShipped(ref, customerId, tracking));
        return list;
    }

    @Transactional
    public void cancel(String ref) {
        shipments.findByOrderRefOrderById(ref).forEach(FulfilmentModel.Shipment::cancel);
    }

    @Transactional(readOnly = true)
    public List<FulfilmentModel.Shipment> forOrder(String ref) {
        return shipments.findByOrderRefOrderById(ref);
    }

    private static RateCardEntry entry(FulfilmentModel.Carrier c) {
        return new RateCardEntry(c.getCode(), c.getName(), c.getBaseCents(), c.getPerKgCents(), c.getZone2Permille(), c.getBaseDays(), c.getFuelSurchargePercent());
    }
}
