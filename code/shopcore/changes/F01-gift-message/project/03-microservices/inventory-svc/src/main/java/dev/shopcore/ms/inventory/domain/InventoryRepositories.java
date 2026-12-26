package dev.shopcore.ms.inventory.domain;

import jakarta.persistence.LockModeType;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public final class InventoryRepositories {
    private InventoryRepositories() {
    }

    public interface Warehouses extends JpaRepository<InventoryModel.Warehouse, Long> {
    }

    public interface StockItems extends JpaRepository<InventoryModel.StockItem, Long> {
        /**
         * Row-locks every stock row of the variant so two checkouts cannot oversell it. Only the stock
         * rows: a join fetch here would also lock the shared warehouse rows and deadlock checkouts.
         */
        @Lock(LockModeType.PESSIMISTIC_WRITE)
        @Query("select s from StockItem s where s.variantId = :variantId order by s.id")
        List<InventoryModel.StockItem> lockForVariant(@Param("variantId") long variantId);

        @Query("select s from StockItem s join fetch s.warehouse where s.variantId = :variantId order by s.id")
        List<InventoryModel.StockItem> forVariant(@Param("variantId") long variantId);
    }

    public interface Reservations extends JpaRepository<InventoryModel.Reservation, Long> {
        Optional<InventoryModel.Reservation> findByOrderRef(String orderRef);

        @Query("select r.orderRef from Reservation r where r.status = 'HELD' and r.expiresAt < :now")
        List<String> expiredRefs(@Param("now") Instant now);
    }

    public interface StockAlerts extends JpaRepository<InventoryModel.StockAlert, Long> {
    }
}
