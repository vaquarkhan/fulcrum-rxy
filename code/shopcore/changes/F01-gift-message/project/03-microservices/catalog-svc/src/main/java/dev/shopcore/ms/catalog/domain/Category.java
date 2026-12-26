package dev.shopcore.ms.catalog.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "categories")
public class Category {

    /** Tax treatment of everything in the category. */
    public enum TaxClass { STANDARD, REDUCED, EXEMPT }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 60)
    private String name;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private TaxClass taxClass;

    protected Category() {
    }

    public Category(String name, TaxClass taxClass) {
        this.name = name;
        this.taxClass = taxClass;
    }

    public Long getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public TaxClass getTaxClass() {
        return taxClass;
    }
}
