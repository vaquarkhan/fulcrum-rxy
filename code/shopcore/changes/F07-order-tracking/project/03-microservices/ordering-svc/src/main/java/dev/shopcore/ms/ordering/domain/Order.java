package dev.shopcore.ms.ordering.domain;

import dev.shopcore.messaging.Problems;
import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import jakarta.persistence.Embedded;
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
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import jakarta.persistence.Version;
import java.time.Instant;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Entity
@Table(name = "orders", indexes = @Index(name = "ix_order_customer", columnList = "customer_id, created_at"))
public class Order {

    public enum Status { PLACED, PAID, ALLOCATED, SHIPPED, DELIVERED, CANCELLED }

    /** The only legal moves; anything else is a bug or a race and is refused. */
    private static final Map<Status, Set<Status>> NEXT = Map.of(
            Status.PLACED, EnumSet.of(Status.PAID, Status.CANCELLED),
            Status.PAID, EnumSet.of(Status.ALLOCATED, Status.CANCELLED),
            Status.ALLOCATED, EnumSet.of(Status.SHIPPED, Status.CANCELLED),
            Status.SHIPPED, EnumSet.of(Status.DELIVERED),
            Status.DELIVERED, EnumSet.noneOf(Status.class),
            Status.CANCELLED, EnumSet.noneOf(Status.class));

    /** Shipping address copied at checkout so later address edits never change a placed order. */
    @Embeddable
    public static class ShipTo {
        @Column(name = "ship_line1", length = 120)
        private String line1;
        @Column(name = "ship_city", length = 60)
        private String city;
        @Column(name = "ship_region", length = 2)
        private String region;
        @Column(name = "ship_postal", length = 10)
        private String postalCode;

        protected ShipTo() {
        }

        public ShipTo(String line1, String city, String region, String postalCode) {
            this.line1 = line1;
            this.city = city;
            this.region = region;
            this.postalCode = postalCode;
        }

        public String getRegion() {
            return region;
        }

        public String getCity() {
            return city;
        }
    }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 40)
    private String orderRef;

    private long customerId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 12)
    private Status status = Status.PLACED;

    private long subtotalCents;
    private long discountCents;
    private long taxCents;
    private long shippingCents;
    private long totalCents;

    @Column(length = 20)
    private String couponCode;

    /** F01: printed on the packing slip. */
    @Column(length = 140)
    private String giftMessage;

    /** F07: from ShipmentShipped. */
    @Column(length = 24)
    private String trackingNo;

    @Embedded
    private ShipTo shipTo;

    @Column(nullable = false)
    private Instant createdAt = Instant.now();

    private Instant updatedAt;

    @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("id ASC")
    private List<Line> lines = new ArrayList<>();

    @Version
    private long version;

    protected Order() {
    }

    public Order(String orderRef, long customerId, ShipTo shipTo, long subtotalCents, long discountCents, long taxCents,
                 long shippingCents, String couponCode) {
        this.orderRef = orderRef;
        this.customerId = customerId;
        this.shipTo = shipTo;
        this.subtotalCents = subtotalCents;
        this.discountCents = discountCents;
        this.taxCents = taxCents;
        this.shippingCents = shippingCents;
        this.totalCents = subtotalCents - discountCents + taxCents + shippingCents;
        this.couponCode = couponCode;
    }

    public void addLine(long variantId, String sku, int qty, long unitCents, long discountCents, long taxCents) {
        lines.add(new Line(this, variantId, sku, qty, unitCents, discountCents, taxCents));
    }

    public void moveTo(Status target) {
        if (!NEXT.get(status).contains(target)) {
            throw Problems.Problem.conflict("order " + orderRef + " cannot go from " + status + " to " + target);
        }
        status = target;
        updatedAt = Instant.now();
    }

    public boolean cancellable() {
        return NEXT.get(status).contains(Status.CANCELLED);
    }

    public void setGiftMessage(String message) {
        this.giftMessage = message == null || message.isBlank() ? null : message.strip();
    }

    public void setTrackingNo(String trackingNo) {
        this.trackingNo = trackingNo;
    }

    public String getTrackingNo() {
        return trackingNo;
    }

    public String getGiftMessage() {
        return giftMessage;
    }

    public Long getId() {
        return id;
    }

    public String getOrderRef() {
        return orderRef;
    }

    public long getCustomerId() {
        return customerId;
    }

    public Status getStatus() {
        return status;
    }

    public long getSubtotalCents() {
        return subtotalCents;
    }

    public long getDiscountCents() {
        return discountCents;
    }

    public long getTaxCents() {
        return taxCents;
    }

    public long getShippingCents() {
        return shippingCents;
    }

    public long getTotalCents() {
        return totalCents;
    }

    public String getCouponCode() {
        return couponCode;
    }

    public ShipTo getShipTo() {
        return shipTo;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public List<Line> getLines() {
        return lines;
    }

    @Entity(name = "OrderLine")
    @Table(name = "order_lines")
    public static class Line {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @ManyToOne(fetch = FetchType.LAZY, optional = false)
        @JoinColumn(name = "order_id")
        private Order order;
        private long variantId;
        @Column(nullable = false, length = 40)
        private String sku;
        private int qty;
        private long unitCents;
        private long discountCents;
        private long taxCents;

        protected Line() {
        }

        public Line(Order order, long variantId, String sku, int qty, long unitCents, long discountCents, long taxCents) {
            this.order = order;
            this.variantId = variantId;
            this.sku = sku;
            this.qty = qty;
            this.unitCents = unitCents;
            this.discountCents = discountCents;
            this.taxCents = taxCents;
        }

        public long getVariantId() {
            return variantId;
        }

        public String getSku() {
            return sku;
        }

        public int getQty() {
            return qty;
        }

        public long getUnitCents() {
            return unitCents;
        }

        public long getDiscountCents() {
            return discountCents;
        }

        public long getTaxCents() {
            return taxCents;
        }
    }
}
