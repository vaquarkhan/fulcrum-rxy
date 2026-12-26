package dev.shopcore.ms.ordering.domain;

import dev.shopcore.messaging.Problems;
import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import jakarta.persistence.Version;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "carts")
public class Cart {

    public enum Status { OPEN, CHECKED_OUT, ABANDONED }

    static final int MAX_LINES = 50;
    static final int MAX_QTY = 100;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private long customerId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 12)
    private Status status = Status.OPEN;

    @OneToMany(mappedBy = "cart", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("id ASC")
    private List<Line> lines = new ArrayList<>();

    @Column(nullable = false)
    private Instant updatedAt = Instant.now();

    @Version
    private long version;

    protected Cart() {
    }

    public Cart(long customerId) {
        this.customerId = customerId;
    }

    /** Adds qty of a variant, merging with an existing line for the same variant. */
    public Line add(long variantId, int qty) {
        requireOpen();
        Line existing = lines.stream().filter(l -> l.variantId == variantId).findFirst().orElse(null);
        if (existing != null) {
            existing.setQty(existing.qty + qty);
            touch();
            return existing;
        }
        if (lines.size() >= MAX_LINES) {
            throw Problems.Problem.rule("cart-full", "a cart holds at most " + MAX_LINES + " lines");
        }
        Line l = new Line(this, variantId, qty);
        lines.add(l);
        touch();
        return l;
    }

    public void changeQty(long lineId, int qty) {
        requireOpen();
        Line l = line(lineId);
        if (qty == 0) {
            lines.remove(l);
        } else {
            l.setQty(qty);
        }
        touch();
    }

    public void remove(long lineId) {
        requireOpen();
        lines.remove(line(lineId));
        touch();
    }

    public void markCheckedOut() {
        requireOpen();
        status = Status.CHECKED_OUT;
        touch();
    }

    public void requireOpen() {
        if (status != Status.OPEN) {
            throw Problems.Problem.rule("cart-closed", "cart " + id + " is " + status);
        }
    }

    private Line line(long lineId) {
        return lines.stream().filter(l -> l.id != null && l.id == lineId).findFirst()
                .orElseThrow(() -> Problems.Problem.notFound("cart line", lineId));
    }

    private void touch() {
        updatedAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public long getCustomerId() {
        return customerId;
    }

    public Status getStatus() {
        return status;
    }

    public List<Line> getLines() {
        return lines;
    }

    @Entity(name = "CartLine")
    @Table(name = "cart_lines")
    public static class Line {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        @ManyToOne(fetch = FetchType.LAZY, optional = false)
        @JoinColumn(name = "cart_id")
        private Cart cart;
        private long variantId;
        private int qty;

        protected Line() {
        }

        public Line(Cart cart, long variantId, int qty) {
            this.cart = cart;
            this.variantId = variantId;
            setQty(qty);
        }

        public void setQty(int qty) {
            if (qty < 1 || qty > MAX_QTY) {
                throw Problems.Problem.rule("bad-quantity", "quantity must be 1.." + MAX_QTY);
            }
            this.qty = qty;
        }

        public Long getId() {
            return id;
        }

        public long getVariantId() {
            return variantId;
        }

        public int getQty() {
            return qty;
        }
    }
}
