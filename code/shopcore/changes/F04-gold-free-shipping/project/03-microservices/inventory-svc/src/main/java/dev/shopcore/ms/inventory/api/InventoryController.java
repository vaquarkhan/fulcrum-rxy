package dev.shopcore.ms.inventory.api;

import dev.shopcore.ms.inventory.app.InventoryService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class InventoryController {

    record LineRequest(@Min(1) long variantId, @Min(1) @Max(100) int qty) {
    }

    record ReserveRequest(@NotBlank String orderRef, @NotBlank @Size(min = 2, max = 2) String region,
                          @NotEmpty @Size(max = 50) List<@Valid LineRequest> lines) {
    }

    private final InventoryService service;

    InventoryController(InventoryService service) {
        this.service = service;
    }

    /** The whole basket in one call. */
    @PostMapping("/reservations")
    InventoryService.Reservation reserve(@Valid @RequestBody ReserveRequest req) {
        return service.reserve(req.orderRef(), req.region().toUpperCase(),
                req.lines().stream().map(l -> new InventoryService.Line(l.variantId(), l.qty())).toList());
    }

    /** Compensation when payment declines; idempotent. */
    @DeleteMapping("/reservations/{ref}")
    void release(@PathVariable String ref) {
        service.release(ref);
    }

    @GetMapping("/inventory/{variantId}")
    List<Map<String, Object>> stock(@PathVariable long variantId) {
        return service.stockFor(variantId).stream().map(s -> Map.<String, Object>of("warehouseId", s.getWarehouse().getId(),
                "warehouse", s.getWarehouse().getCode(), "region", s.getWarehouse().getRegion(), "onHand", s.getOnHand(),
                "reserved", s.getReserved(), "available", s.available())).toList();
    }
}
