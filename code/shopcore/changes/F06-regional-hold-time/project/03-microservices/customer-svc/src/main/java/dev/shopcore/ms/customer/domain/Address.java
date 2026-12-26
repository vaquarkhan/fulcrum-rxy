package dev.shopcore.ms.customer.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

@Entity
@Table(name = "addresses", indexes = @Index(name = "ix_address_customer", columnList = "customer_id"))
public class Address {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "customer_id")
    private Customer customer;

    @Column(nullable = false, length = 120)
    private String line1;

    @Column(nullable = false, length = 60)
    private String city;

    /** Two-letter region code; drives tax and shipping zone. */
    @Column(nullable = false, length = 2)
    private String region;

    @Column(nullable = false, length = 10)
    private String postalCode;

    private boolean defaultShipping;

    protected Address() {
    }

    public Address(Customer customer, String line1, String city, String region, String postalCode, boolean defaultShipping) {
        this.customer = customer;
        this.line1 = line1;
        this.city = city;
        this.region = region;
        this.postalCode = postalCode;
        this.defaultShipping = defaultShipping;
    }

    public void clearDefault() {
        defaultShipping = false;
    }

    public Long getId() {
        return id;
    }

    public Customer getCustomer() {
        return customer;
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
