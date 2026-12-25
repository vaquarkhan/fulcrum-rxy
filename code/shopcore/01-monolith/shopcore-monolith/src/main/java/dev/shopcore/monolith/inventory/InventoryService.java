package dev.shopcore.monolith.inventory;

import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.common.Events;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class InventoryService {
    private static final Logger log = LoggerFactory.getLogger(InventoryService.class);
    static final Duration HOLD = Duration.ofMinutes(15);
    /** F06: regions served by slower carriers keep the hold longer. */
    static final Duration SLOW_REGION_HOLD = Duration.ofMinutes(30);

    static Duration holdFor(String region) {
        return "IL".equals(region) || "WA".equals(region) ? SLOW_REGION_HOLD : HOLD;
    }

    public record ReserveLine(long variantId, int qty) {
    }

    /** Where each line will ship from. */
    public record Allocation(long variantId, int qty, long warehouseId, String warehouseRegion) {
    }

    public record ReservationResult(String orderRef, Instant expiresAt, List<Allocation> allocations) {
    }

    private final InventoryRepositories.StockItems stock;
    private final InventoryRepositories.Reservations reservations;
    private final InventoryRepositories.StockAlerts alerts;
    private final ApplicationEventPublisher events;

    InventoryService(InventoryRepositories.StockItems stock, InventoryRepositories.Reservations reservations,
                     InventoryRepositories.StockAlerts alerts, ApplicationEventPublisher events) {
        this.stock = stock;
        this.reservations = reservations;
        this.alerts = alerts;
        this.events = events;
    }

    /**
     * Holds stock for every line in one warehouse per line, preferring a warehouse in the
     * customer's region. Variants are locked in id order so concurrent checkouts cannot deadlock.
     */
    @Transactional
    public ReservationResult reserve(String orderRef, String region, List<ReserveLine> lines) {
        if (reservations.findByOrderRef(orderRef).isPresent()) {
            throw new Errors.Conflict("reservation already exists for " + orderRef);
        }
        InventoryModel.Reservation r = new InventoryModel.Reservation(orderRef, Instant.now().plus(holdFor(region)));
        List<Allocation> out = new ArrayList<>();
        List<ReserveLine> ordered = lines.stream().sorted(Comparator.comparingLong(ReserveLine::variantId)).toList();
        for (ReserveLine line : ordered) {
            List<InventoryModel.StockItem> rows = stock.lockForVariant(line.variantId());
            InventoryModel.StockItem pick = rows.stream()
                    .filter(s -> s.available() >= line.qty())
                    .min(Comparator.comparing((InventoryModel.StockItem s) -> !s.getWarehouse().getRegion().equals(region))
                            .thenComparing(s -> -s.available()))
                    .orElseThrow(() -> new Errors.BusinessRule("out-of-stock", "variant " + line.variantId() + " is out of stock"));
            pick.hold(line.qty());
            r.add(pick, line.qty());
            out.add(new Allocation(line.variantId(), line.qty(), pick.getWarehouse().getId(), pick.getWarehouse().getRegion()));
            if (pick.isLow()) {
                alerts.save(new InventoryModel.StockAlert(line.variantId(), pick.getWarehouse().getId(), pick.available()));
                events.publishEvent(new Events.StockLow(line.variantId(), pick.getWarehouse().getId(), pick.available()));
            }
        }
        reservations.save(r);
        return new ReservationResult(orderRef, r.getExpiresAt(), out);
    }

    /** Stock leaves the shelf: called when the shipment is handed to the carrier. */
    @Transactional
    public void commit(String orderRef) {
        InventoryModel.Reservation r = held(orderRef);
        r.getLines().forEach(l -> l.getStockItem().ship(l.getQty()));
        r.setStatus(InventoryModel.ReservationStatus.COMMITTED);
    }

    @Transactional
    public void release(String orderRef) {
        reservations.findByOrderRef(orderRef)
                .filter(r -> r.getStatus() == InventoryModel.ReservationStatus.HELD)
                .ifPresent(r -> {
                    r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
                    r.setStatus(InventoryModel.ReservationStatus.RELEASED);
                });
    }

    @Transactional(readOnly = true)
    public List<InventoryModel.StockItem> stockFor(long variantId) {
        return stock.forVariant(variantId);
    }

    /** Frees holds that were never confirmed (abandoned or failed checkouts). */
    @Scheduled(fixedDelay = 30_000)
    @Transactional
    public void expireHolds() {
        for (String ref : reservations.expiredRefs(Instant.now())) {
            reservations.findByOrderRef(ref).ifPresent(r -> {
                r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
                r.setStatus(InventoryModel.ReservationStatus.EXPIRED);
            });
            log.info("expired stock hold {}", ref);
        }
    }

    private InventoryModel.Reservation held(String orderRef) {
        InventoryModel.Reservation r = reservations.findByOrderRef(orderRef)
                .orElseThrow(() -> new Errors.NotFound("reservation", orderRef));
        if (r.getStatus() != InventoryModel.ReservationStatus.HELD) {
            throw new Errors.Conflict("reservation " + orderRef + " is " + r.getStatus());
        }
        return r;
    }
}
