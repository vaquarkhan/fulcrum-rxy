package dev.shopcore.ms.ordering.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

/**
 * Read-only local copies of data other contexts own, kept current by their events. They let the
 * checkout validate and price shipping without calling those services. Ordering never edits them.
 */
public final class Replicas {
    private Replicas() {
    }

    @Entity(name = "CustomerReplica")
    @Table(name = "customer_replica")
    public static class CustomerReplica {
        @Id
        private Long customerId;
        @Column(nullable = false, length = 10)
        private String tier;
        private int loyaltyPercent;
        @Column(nullable = false)
        private Instant updatedAt = Instant.now();

        protected CustomerReplica() {
        }

        public CustomerReplica(long customerId, String tier, int loyaltyPercent) {
            this.customerId = customerId;
            this.tier = tier;
            this.loyaltyPercent = loyaltyPercent;
        }

        public void update(String tier, int loyaltyPercent) {
            this.tier = tier;
            this.loyaltyPercent = loyaltyPercent;
            this.updatedAt = Instant.now();
        }

        public Long getCustomerId() {
            return customerId;
        }

        public String getTier() {
            return tier;
        }

        public int getLoyaltyPercent() {
            return loyaltyPercent;
        }
    }

    @Entity(name = "AddressReplica")
    @Table(name = "address_replica", indexes = @Index(name = "ix_addr_replica_customer", columnList = "customer_id"))
    public static class AddressReplica {
        @Id
        private Long id;
        private long customerId;
        @Column(nullable = false, length = 120)
        private String line1;
        @Column(nullable = false, length = 60)
        private String city;
        @Column(nullable = false, length = 2)
        private String region;
        @Column(nullable = false, length = 10)
        private String postalCode;
        private boolean defaultShipping;

        protected AddressReplica() {
        }

        public AddressReplica(long id, long customerId, String line1, String city, String region, String postalCode,
                              boolean defaultShipping) {
            this.id = id;
            this.customerId = customerId;
            this.line1 = line1;
            this.city = city;
            this.region = region;
            this.postalCode = postalCode;
            this.defaultShipping = defaultShipping;
        }

        public Long getId() {
            return id;
        }

        public String getLine1() {
            return line1;
        }

        public String getCity() {
            return city;
        }

        public String getRegion() {
            return region;
        }

        public String getPostalCode() {
            return postalCode;
        }

        public boolean isDefaultShipping() {
            return defaultShipping;
        }
    }

    @Entity(name = "VariantReplica")
    @Table(name = "variant_replica")
    public static class VariantReplica {
        @Id
        private Long variantId;
        @Column(nullable = false, length = 40)
        private String sku;
        private long categoryId;
        @Column(nullable = false, length = 10)
        private String taxClass;
        private int weightGrams;
        private boolean active;

        protected VariantReplica() {
        }

        public VariantReplica(long variantId, String sku, long categoryId, String taxClass, int weightGrams, boolean active) {
            this.variantId = variantId;
            this.sku = sku;
            this.categoryId = categoryId;
            this.taxClass = taxClass;
            this.weightGrams = weightGrams;
            this.active = active;
        }

        public Long getVariantId() {
            return variantId;
        }

        public String getSku() {
            return sku;
        }

        public long getCategoryId() {
            return categoryId;
        }

        public String getTaxClass() {
            return taxClass;
        }

        public int getWeightGrams() {
            return weightGrams;
        }

        public boolean isActive() {
            return active;
        }
    }

    /** Copy of the fulfilment rate card; same pricing rule as the carrier it mirrors. */
    @Entity(name = "CarrierReplica")
    @Table(name = "carrier_replica")
    public static class CarrierReplica {
        @Id
        @Column(length = 10)
        private String code;
        private long baseCents;
        private long perKgCents;
        private int zone2Permille;
        private int baseDays;
        private int fuelSurchargePercent;

        protected CarrierReplica() {
        }

        public CarrierReplica(String code, long baseCents, long perKgCents, int zone2Permille, int baseDays,
                              int fuelSurchargePercent) {
            this.fuelSurchargePercent = fuelSurchargePercent;
            this.code = code;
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
    }

    public interface Customers extends JpaRepository<CustomerReplica, Long> {
    }

    public interface Addresses extends JpaRepository<AddressReplica, Long> {
        List<AddressReplica> findByCustomerIdOrderByIdAsc(long customerId);

        void deleteByCustomerId(long customerId);
    }

    public interface Variants extends JpaRepository<VariantReplica, Long> {
    }

    public interface Carriers extends JpaRepository<CarrierReplica, String> {
    }
}
