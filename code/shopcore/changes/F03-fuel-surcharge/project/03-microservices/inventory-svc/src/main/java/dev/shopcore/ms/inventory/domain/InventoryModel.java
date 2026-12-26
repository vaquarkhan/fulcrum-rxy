package dev.shopcore.ms.inventory.domain;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

public final class InventoryModel {
    private InventoryModel() {
    }

    @Entity(name = "Warehouse")
    @Table(name = "warehouses")
    public static class Warehouse {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, unique = true, length = 10)
        private String code;
        /** Region the warehouse ships from; same-region warehouses are preferred. */
        @Column(nullable = false, length = 2)
        private String region;

        protected Warehouse() {
        }

        public Warehouse(String code, String region) {
            this.code = code;
            this.region = region;
        }

        public Long getId() {
            return id;
        }

        public String getCode() {
            return code;
        }

        public String getRegion() {
            return region;
        }
    }

    @Entity(name = "StockItem")
    @Table(name = "stock_items", uniqueConstraints = @UniqueConstraint(columnNames = {"warehouse_id", "variant_id"}),
            indexes = @Index(name = "ix_stock_variant", columnList = "variant_id"))
    public static class StockItem {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @ManyToOne(fetch = FetchType.LAZY, optional = false)
        @JoinColumn(name = "warehouse_id")
        private Warehouse warehouse;
        private long variantId;
        private long onHand;
        private long reserved;
        private long lowStockThreshold = 20;

        protected StockItem() {
        }

        public StockItem(Warehouse warehouse, long variantId, long onHand) {
            this.warehouse = warehouse;
            this.variantId = variantId;
            this.onHand = onHand;
        }

        public long available() {
            return onHand - reserved;
        }

        public void hold(long qty) {
            reserved += qty;
        }

        public void release(long qty) {
            reserved = Math.max(0, reserved - qty);
        }

        public void ship(long qty) {
            onHand -= qty;
            reserved = Math.max(0, reserved - qty);
        }

        public void restock(long qty) {
            onHand += qty;
        }

        public boolean isLow() {
            return available() < lowStockThreshold;
        }

        public Long getId() {
            return id;
        }

        public Warehouse getWarehouse() {
            return warehouse;
        }

        public long getVariantId() {
            return variantId;
        }

        public long getOnHand() {
            return onHand;
        }

        public long getReserved() {
            return reserved;
        }
    }

    public enum ReservationStatus { HELD, COMMITTED, RELEASED, EXPIRED }

    @Entity(name = "Reservation")
    @Table(name = "reservations", indexes = @Index(name = "ix_reservation_status_expiry", columnList = "status, expires_at"))
    public static class Reservation {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, unique = true, length = 40)
        private String orderRef;
        @Enumerated(EnumType.STRING)
        @Column(nullable = false, length = 10)
        private ReservationStatus status = ReservationStatus.HELD;
        @Column(nullable = false)
        private Instant expiresAt;
        @Column(nullable = false)
        private Instant createdAt = Instant.now();
        @OneToMany(mappedBy = "reservation", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<ReservationLine> lines = new ArrayList<>();

        protected Reservation() {
        }

        public Reservation(String orderRef, Instant expiresAt) {
            this.orderRef = orderRef;
            this.expiresAt = expiresAt;
        }

        public void add(StockItem item, int qty) {
            lines.add(new ReservationLine(this, item, qty));
        }

        public void setStatus(ReservationStatus s) {
            status = s;
        }

        public Long getId() {
            return id;
        }

        public String getOrderRef() {
            return orderRef;
        }

        public ReservationStatus getStatus() {
            return status;
        }

        public Instant getExpiresAt() {
            return expiresAt;
        }

        public List<ReservationLine> getLines() {
            return lines;
        }
    }

    @Entity(name = "ReservationLine")
    @Table(name = "reservation_lines")
    public static class ReservationLine {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @ManyToOne(fetch = FetchType.LAZY, optional = false)
        @JoinColumn(name = "reservation_id")
        private Reservation reservation;
        @ManyToOne(fetch = FetchType.LAZY, optional = false)
        @JoinColumn(name = "stock_item_id")
        private StockItem stockItem;
        private int qty;

        protected ReservationLine() {
        }

        public ReservationLine(Reservation reservation, StockItem stockItem, int qty) {
            this.reservation = reservation;
            this.stockItem = stockItem;
            this.qty = qty;
        }

        public StockItem getStockItem() {
            return stockItem;
        }

        public int getQty() {
            return qty;
        }
    }

    @Entity(name = "StockAlert")
    @Table(name = "stock_alerts")
    public static class StockAlert {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        private long variantId;
        private long warehouseId;
        private long available;
        @Column(nullable = false)
        private Instant raisedAt = Instant.now();

        protected StockAlert() {
        }

        public StockAlert(long variantId, long warehouseId, long available) {
            this.variantId = variantId;
            this.warehouseId = warehouseId;
            this.available = available;
        }
    }
}
