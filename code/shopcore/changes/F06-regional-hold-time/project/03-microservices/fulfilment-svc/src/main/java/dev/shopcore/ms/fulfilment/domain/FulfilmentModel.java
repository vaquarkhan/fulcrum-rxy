package dev.shopcore.ms.fulfilment.domain;

import dev.shopcore.messaging.Problems;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

public final class FulfilmentModel {
    private FulfilmentModel() {
    }

    /** A carrier's rate card: base + per started kg, multiplied per zone (same region = zone 1). */
    @Entity(name = "Carrier")
    @Table(name = "carriers")
    public static class Carrier {
        @Id
        @Column(length = 10)
        private String code;
        @Column(nullable = false, length = 60)
        private String name;
        private long baseCents;
        private long perKgCents;
        private int zone2Permille;
        private int baseDays;
        /** F03: fuel surcharge on every shipment, in percent. */
        private int fuelSurchargePercent = 7;

        protected Carrier() {
        }

        public Carrier(String code, String name, long baseCents, long perKgCents, int zone2Permille, int baseDays) {
            this.code = code;
            this.name = name;
            this.baseCents = baseCents;
            this.perKgCents = perKgCents;
            this.zone2Permille = zone2Permille;
            this.baseDays = baseDays;
        }

        public long price(int weightGrams, int zone) {
            long kg = Math.max(1, (weightGrams + 999) / 1000);
            long cents = baseCents + perKgCents * kg;
            long zoned = zone == 1 ? cents : cents * zone2Permille / 1000;
            return zoned * (100 + fuelSurchargePercent) / 100;
        }

        public int etaDays(int zone) {
            return baseDays + (zone == 1 ? 0 : 2);
        }

        public String getCode() {
            return code;
        }

        public String getName() {
            return name;
        }

        public int getFuelSurchargePercent() {
            return fuelSurchargePercent;
        }

        public long getBaseCents() {
            return baseCents;
        }

        public long getPerKgCents() {
            return perKgCents;
        }

        public int getZone2Permille() {
            return zone2Permille;
        }

        public int getBaseDays() {
            return baseDays;
        }
    }

    public enum ShipmentStatus { ALLOCATED, SHIPPED, DELIVERED, CANCELLED }

    @Entity(name = "Shipment")
    @Table(name = "shipments", indexes = @Index(name = "ix_shipment_order", columnList = "order_ref"))
    public static class Shipment {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @Column(nullable = false, length = 40)
        private String orderRef;
        private long warehouseId;
        @Column(nullable = false, length = 10)
        private String carrierCode;
        @Enumerated(EnumType.STRING)
        @Column(nullable = false, length = 10)
        private ShipmentStatus status = ShipmentStatus.ALLOCATED;
        @Column(length = 24)
        private String trackingNo;
        private int units;
        private int weightGrams;
        private int etaDays;
        @Column(nullable = false)
        private Instant createdAt = Instant.now();
        private Instant shippedAt;

        protected Shipment() {
        }

        public Shipment(String orderRef, long warehouseId, String carrierCode, int units, int weightGrams, int etaDays) {
            this.orderRef = orderRef;
            this.warehouseId = warehouseId;
            this.carrierCode = carrierCode;
            this.units = units;
            this.weightGrams = weightGrams;
            this.etaDays = etaDays;
        }

        public void ship(String tracking) {
            if (status != ShipmentStatus.ALLOCATED) {
                throw Problems.Problem.conflict("shipment " + id + " is " + status);
            }
            status = ShipmentStatus.SHIPPED;
            trackingNo = tracking;
            shippedAt = Instant.now();
        }

        public void deliver() {
            if (status != ShipmentStatus.SHIPPED) {
                throw Problems.Problem.conflict("shipment " + id + " is " + status);
            }
            status = ShipmentStatus.DELIVERED;
        }

        public void cancel() {
            if (status == ShipmentStatus.ALLOCATED) {
                status = ShipmentStatus.CANCELLED;
            }
        }

        public Long getId() {
            return id;
        }

        public String getOrderRef() {
            return orderRef;
        }

        public ShipmentStatus getStatus() {
            return status;
        }

        public String getTrackingNo() {
            return trackingNo;
        }

        public int getEtaDays() {
            return etaDays;
        }

        public String getCarrierCode() {
            return carrierCode;
        }

        public long getWarehouseId() {
            return warehouseId;
        }
    }
}
