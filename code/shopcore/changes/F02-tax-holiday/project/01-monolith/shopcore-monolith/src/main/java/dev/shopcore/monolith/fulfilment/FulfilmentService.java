package dev.shopcore.monolith.fulfilment;

import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.common.Events;
import dev.shopcore.monolith.inventory.InventoryService;
import dev.shopcore.monolith.ordering.Order;
import dev.shopcore.monolith.ordering.OrderService;
import dev.shopcore.monolith.payment.PaymentService;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.context.ApplicationEventPublisher;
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

    /** A parcel to price: where it leaves from, how heavy it is. */
    public record Parcel(String fromRegion, int weightGrams) {
    }

    public record ShippingQuote(String carrierCode, long cents, int etaDays) {
    }

    /** One allocated line: which warehouse ships how many units of what weight. */
    public record AllocatedLine(long warehouseId, String warehouseRegion, int qty, int unitWeightGrams) {
    }

    private final Carriers carriers;
    private final Shipments shipments;
    private final InventoryService inventory;
    private final PaymentService payments;
    private final OrderService orders;
    private final ApplicationEventPublisher events;

    FulfilmentService(Carriers carriers, Shipments shipments, InventoryService inventory, PaymentService payments,
                      OrderService orders, ApplicationEventPublisher events) {
        this.carriers = carriers;
        this.shipments = shipments;
        this.inventory = inventory;
        this.payments = payments;
        this.orders = orders;
        this.events = events;
    }

    /** Cheapest carrier for all parcels together; the order's ETA is the slowest parcel. */
    @Transactional(readOnly = true)
    public ShippingQuote quote(String toRegion, List<Parcel> parcels) {
        List<FulfilmentModel.Carrier> all = carriers.findAll();
        return all.stream().map(c -> {
            long cents = 0;
            int eta = 0;
            for (Parcel p : parcels) {
                int zone = p.fromRegion().equals(toRegion) ? 1 : 2;
                cents += c.price(p.weightGrams(), zone);
                eta = Math.max(eta, c.etaDays(zone));
            }
            return new ShippingQuote(c.getCode(), cents, eta);
        }).min(Comparator.comparingLong(ShippingQuote::cents))
                .orElseThrow(() -> new Errors.BusinessRule("no-carrier", "no carrier configured"));
    }

    /** Groups allocated lines by warehouse into parcels. */
    public static List<Parcel> parcels(List<AllocatedLine> lines) {
        Map<Long, int[]> weight = new LinkedHashMap<>();
        Map<Long, String> region = new LinkedHashMap<>();
        for (AllocatedLine l : lines) {
            weight.computeIfAbsent(l.warehouseId(), k -> new int[1])[0] += l.qty() * l.unitWeightGrams();
            region.put(l.warehouseId(), l.warehouseRegion());
        }
        return weight.entrySet().stream().map(e -> new Parcel(region.get(e.getKey()), e.getValue()[0])).toList();
    }

    /** Opens one shipment per warehouse for a paid order. */
    @Transactional
    public List<FulfilmentModel.Shipment> allocate(String orderRef, String toRegion, String carrierCode, List<AllocatedLine> lines) {
        Map<Long, int[]> byWarehouse = new LinkedHashMap<>();
        Map<Long, String> regionOf = new LinkedHashMap<>();
        for (AllocatedLine l : lines) {
            int[] acc = byWarehouse.computeIfAbsent(l.warehouseId(), k -> new int[2]);
            acc[0] += l.qty();
            acc[1] += l.qty() * l.unitWeightGrams();
            regionOf.put(l.warehouseId(), l.warehouseRegion());
        }
        FulfilmentModel.Carrier carrier = carriers.findById(carrierCode)
                .orElseThrow(() -> new Errors.NotFound("carrier", carrierCode));
        List<FulfilmentModel.Shipment> created = byWarehouse.entrySet().stream()
                .map(e -> new FulfilmentModel.Shipment(orderRef, e.getKey(), carrierCode, e.getValue()[0], e.getValue()[1],
                        carrier.etaDays(regionOf.get(e.getKey()).equals(toRegion) ? 1 : 2)))
                .toList();
        return shipments.saveAll(created);
    }

    /** Hands every parcel to the carrier: stock leaves the shelf and the card is captured. */
    @Transactional
    public List<FulfilmentModel.Shipment> ship(String orderRef) {
        List<FulfilmentModel.Shipment> list = shipments.findByOrderRefOrderById(orderRef);
        if (list.isEmpty()) {
            throw new Errors.NotFound("shipments for order", orderRef);
        }
        inventory.commit(orderRef);
        payments.capture(orderRef);
        String tracking = null;
        for (FulfilmentModel.Shipment s : list) {
            tracking = "1Z" + Long.toString(ThreadLocalRandom.current().nextLong(1L << 40, 1L << 48), 36).toUpperCase();
            s.ship(tracking);
        }
        orders.advance(orderRef, Order.Status.SHIPPED);
        Order o = orders.byRef(orderRef);
        events.publishEvent(new Events.OrderShipped(o.getId(), orderRef, o.getCustomerId(), tracking));
        return list;
    }

    /** Runs inside the cancelling transaction, so order and shipments change together or not at all. */
    @org.springframework.context.event.EventListener
    public void onOrderCancelled(Events.OrderCancelled e) {
        shipments.findByOrderRefOrderById(e.orderRef()).forEach(FulfilmentModel.Shipment::cancel);
    }

    @Transactional(readOnly = true)
    public List<FulfilmentModel.Shipment> forOrder(String orderRef) {
        return shipments.findByOrderRefOrderById(orderRef);
    }
}
