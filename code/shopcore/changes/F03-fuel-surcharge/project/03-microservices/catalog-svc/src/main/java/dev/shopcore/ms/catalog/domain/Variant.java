package dev.shopcore.ms.catalog.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

/** A sellable stock-keeping unit: one size and colour of a product. */
@Entity
@Table(name = "variants")
public class Variant {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 40)
    private String sku;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "product_id")
    private Product product;

    @Column(length = 10)
    private String size;

    @Column(length = 20)
    private String colour;

    private int weightGrams;

    private boolean active = true;

    protected Variant() {
    }

    public Variant(Product product, String sku, String size, String colour, int weightGrams) {
        this.product = product;
        this.sku = sku;
        this.size = size;
        this.colour = colour;
        this.weightGrams = weightGrams;
    }

    public void retire() {
        active = false;
    }

    public Long getId() {
        return id;
    }

    public String getSku() {
        return sku;
    }

    public Product getProduct() {
        return product;
    }

    public String getSize() {
        return size;
    }

    public String getColour() {
        return colour;
    }

    public int getWeightGrams() {
        return weightGrams;
    }

    public boolean isActive() {
        return active && product.isActive();
    }
}
