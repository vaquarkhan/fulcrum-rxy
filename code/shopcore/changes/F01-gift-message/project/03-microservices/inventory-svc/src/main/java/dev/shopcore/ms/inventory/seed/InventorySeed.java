package dev.shopcore.ms.inventory.seed;

import dev.shopcore.ms.inventory.domain.InventoryModel;
import dev.shopcore.ms.inventory.domain.InventoryRepositories;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** This context's slice of the shared test population (same values as the monolith seed). */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class InventorySeed implements ApplicationRunner {
    static final int VARIANTS = 900;

    private final InventoryRepositories.Warehouses warehouses;
    private final InventoryRepositories.StockItems stock;

    InventorySeed(InventoryRepositories.Warehouses warehouses, InventoryRepositories.StockItems stock) {
        this.warehouses = warehouses;
        this.stock = stock;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (warehouses.count() > 0) {
            return;
        }
        List<InventoryModel.Warehouse> whs = warehouses.saveAll(List.of(
                new InventoryModel.Warehouse("W-WEST", "CA"), new InventoryModel.Warehouse("W-EAST", "NY"),
                new InventoryModel.Warehouse("W-CENT", "TX")));
        List<InventoryModel.StockItem> items = new ArrayList<>();
        for (int n = 1; n <= VARIANTS; n++) {
            for (InventoryModel.Warehouse w : whs) {
                if (n % 7 == 0 && w.getCode().equals("W-EAST")) {
                    continue;
                }
                items.add(new InventoryModel.StockItem(w, n, 1_000_000));
            }
        }
        stock.saveAll(items);
    }
}
