package dev.shopcore.monolith.inventory;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
class InventoryController {

    record StockView(long warehouseId, String warehouse, String region, long onHand, long reserved, long available) {
    }

    private final InventoryService service;

    InventoryController(InventoryService service) {
        this.service = service;
    }

    @GetMapping("/inventory/{variantId}")
    List<StockView> stock(@PathVariable long variantId) {
        return service.stockFor(variantId).stream()
                .map(s -> new StockView(s.getWarehouse().getId(), s.getWarehouse().getCode(), s.getWarehouse().getRegion(),
                        s.getOnHand(), s.getReserved(), s.available()))
                .toList();
    }
}
