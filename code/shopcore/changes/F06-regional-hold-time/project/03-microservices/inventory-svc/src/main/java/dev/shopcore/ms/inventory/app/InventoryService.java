package dev.shopcore.ms.inventory.app;

import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.inventory.domain.InventoryModel;
import dev.shopcore.ms.inventory.domain.InventoryRepositories;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** The monolith's reservation logic, now behind one batched call for the whole basket. */
@Service
public class InventoryService {
    static final Duration HOLD = Duration.ofMinutes(15);
    /** F06: regions served by slower carriers keep the hold longer. */
    static final Duration SLOW_REGION_HOLD = Duration.ofMinutes(30);

    static Duration holdFor(String region) {
        return "IL".equals(region) || "WA".equals(region) ? SLOW_REGION_HOLD : HOLD;
    }

    public record Line(long variantId, int qty) {
    }

    public record Allocation(long variantId, int qty, long warehouseId, String warehouseRegion) {
    }

    public record Reservation(String orderRef, Instant expiresAt, List<Allocation> allocations) {
    }

    private final InventoryRepositories.StockItems stock;
    private final InventoryRepositories.Reservations reservations;
    private final InventoryRepositories.StockAlerts alerts;

    InventoryService(InventoryRepositories.StockItems stock, InventoryRepositories.Reservations reservations,
                     InventoryRepositories.StockAlerts alerts) {
        this.stock = stock;
        this.reservations = reservations;
        this.alerts = alerts;
    }

    /** All lines or none, in one local transaction; variants locked in id order (no deadlocks). */
    @Transactional
    public Reservation reserve(String orderRef, String region, List<Line> lines) {
        if (reservations.findByOrderRef(orderRef).isPresent()) {
            throw Problems.Problem.conflict("reservation already exists for " + orderRef);
        }
        InventoryModel.Reservation r = new InventoryModel.Reservation(orderRef, Instant.now().plus(holdFor(region)));
        List<Allocation> out = new ArrayList<>();
        for (Line line : lines.stream().sorted(Comparator.comparingLong(Line::variantId)).toList()) {
            InventoryModel.StockItem pick = stock.lockForVariant(line.variantId()).stream()
                    .filter(s -> s.available() >= line.qty())
                    .min(Comparator.comparing((InventoryModel.StockItem s) -> !s.getWarehouse().getRegion().equals(region))
                            .thenComparing(s -> -s.available()))
                    .orElseThrow(() -> Problems.Problem.rule("out-of-stock", "variant " + line.variantId() + " is out of stock"));
            pick.hold(line.qty());
            r.add(pick, line.qty());
            out.add(new Allocation(line.variantId(), line.qty(), pick.getWarehouse().getId(), pick.getWarehouse().getRegion()));
            if (pick.isLow()) {
                alerts.save(new InventoryModel.StockAlert(line.variantId(), pick.getWarehouse().getId(), pick.available()));
            }
        }
        reservations.save(r);
        return new Reservation(orderRef, r.getExpiresAt(), out);
    }

    @Transactional
    public void commit(String orderRef) {
        reservations.findByOrderRef(orderRef).filter(r -> r.getStatus() == InventoryModel.ReservationStatus.HELD).ifPresent(r -> {
            r.getLines().forEach(l -> l.getStockItem().ship(l.getQty()));
            r.setStatus(InventoryModel.ReservationStatus.COMMITTED);
        });
    }

    @Transactional
    public void release(String orderRef) {
        reservations.findByOrderRef(orderRef).filter(r -> r.getStatus() == InventoryModel.ReservationStatus.HELD).ifPresent(r -> {
            r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
            r.setStatus(InventoryModel.ReservationStatus.RELEASED);
        });
    }

    @Transactional(readOnly = true)
    public List<InventoryModel.StockItem> stockFor(long variantId) {
        return stock.forVariant(variantId);
    }

    @Scheduled(fixedDelay = 30_000)
    @Transactional
    public void expireHolds() {
        for (String ref : reservations.expiredRefs(Instant.now())) {
            reservations.findByOrderRef(ref).ifPresent(r -> {
                r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
                r.setStatus(InventoryModel.ReservationStatus.EXPIRED);
            });
        }
    }
}
