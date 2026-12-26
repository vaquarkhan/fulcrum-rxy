package dev.shopcore.dm.inventory;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.inventory.InventoryModel;
import dev.shopcore.platform.inventory.InventoryRepositories;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import java.time.Duration;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@EnableScheduling
@Import(PlatformConfig.class)
public class InventoryApplication {
    public static void main(String[] args) {
        SpringApplication.run(InventoryApplication.class, args);
    }
}

@Service
class InventoryService {
    static final Duration HOLD = Duration.ofMinutes(15);
    /** F06: regions served by slower carriers keep the hold longer. */
    static final Duration SLOW_REGION_HOLD = Duration.ofMinutes(30);

    static Duration holdFor(String region) {
        return "IL".equals(region) || "WA".equals(region) ? SLOW_REGION_HOLD : HOLD;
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

    /**
     * Holds ONE line. The checkout calls this once per cart line, each in its own transaction, so
     * a failure part-way leaves earlier lines held until the caller compensates or they expire.
     */
    @Transactional
    Dtos.ReservedLine reserveLine(Dtos.ReserveLineRequest req) {
        InventoryModel.Reservation r = reservations.findByOrderRef(req.orderRef())
                .orElseGet(() -> reservations.save(new InventoryModel.Reservation(req.orderRef(), Instant.now().plus(holdFor(req.region())))));
        List<InventoryModel.StockItem> rows = stock.lockForVariant(req.variantId());
        InventoryModel.StockItem pick = rows.stream()
                .filter(s -> s.available() >= req.qty())
                .min(Comparator.comparing((InventoryModel.StockItem s) -> !s.getWarehouse().getRegion().equals(req.region()))
                        .thenComparing(s -> -s.available()))
                .orElseThrow(() -> new Errors.BusinessRule("out-of-stock", "variant " + req.variantId() + " is out of stock"));
        pick.hold(req.qty());
        r.add(pick, req.qty());
        if (pick.isLow()) {
            alerts.save(new InventoryModel.StockAlert(req.variantId(), pick.getWarehouse().getId(), pick.available()));
        }
        return new Dtos.ReservedLine(req.variantId(), req.qty(), pick.getWarehouse().getId(), pick.getWarehouse().getRegion());
    }

    @Transactional
    void commit(String ref) {
        InventoryModel.Reservation r = reservations.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("reservation", ref));
        if (r.getStatus() != InventoryModel.ReservationStatus.HELD) {
            throw new Errors.Conflict("reservation " + ref + " is " + r.getStatus());
        }
        r.getLines().forEach(l -> l.getStockItem().ship(l.getQty()));
        r.setStatus(InventoryModel.ReservationStatus.COMMITTED);
    }

    @Transactional
    void release(String ref) {
        reservations.findByOrderRef(ref).filter(r -> r.getStatus() == InventoryModel.ReservationStatus.HELD).ifPresent(r -> {
            r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
            r.setStatus(InventoryModel.ReservationStatus.RELEASED);
        });
    }

    @Transactional(readOnly = true)
    List<Map<String, Object>> stockFor(long variantId) {
        return stock.forVariant(variantId).stream().map(s -> Map.<String, Object>of("warehouseId", s.getWarehouse().getId(),
                "warehouse", s.getWarehouse().getCode(), "region", s.getWarehouse().getRegion(), "onHand", s.getOnHand(),
                "reserved", s.getReserved(), "available", s.available())).toList();
    }

    @Scheduled(fixedDelay = 30_000)
    @Transactional
    void expireHolds() {
        for (String ref : reservations.expiredRefs(Instant.now())) {
            reservations.findByOrderRef(ref).ifPresent(r -> {
                r.getLines().forEach(l -> l.getStockItem().release(l.getQty()));
                r.setStatus(InventoryModel.ReservationStatus.EXPIRED);
            });
        }
    }
}

@RestController
class InventoryController {
    private final InventoryService service;

    InventoryController(InventoryService service) {
        this.service = service;
    }

    @PostMapping("/reservations/lines")
    Dtos.ReservedLine reserveLine(@RequestBody Dtos.ReserveLineRequest req) {
        return service.reserveLine(req);
    }

    @PostMapping("/reservations/{ref}/commit")
    void commit(@PathVariable String ref) {
        service.commit(ref);
    }

    @PostMapping("/reservations/{ref}/release")
    void release(@PathVariable String ref) {
        service.release(ref);
    }

    @GetMapping("/inventory/{variantId}")
    List<Map<String, Object>> stock(@PathVariable long variantId) {
        return service.stockFor(variantId);
    }
}
