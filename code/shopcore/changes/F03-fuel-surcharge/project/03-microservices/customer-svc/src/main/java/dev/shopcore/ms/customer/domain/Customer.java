package dev.shopcore.ms.customer.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Version;
import java.time.Instant;

@Entity
@Table(name = "customers")
public class Customer {

    public enum Tier {
        STANDARD(0, 0), SILVER(2, 1_000), GOLD(5, 5_000);

        /** Loyalty discount in percent, and the lifetime points needed to reach the tier. */
        public final int discountPercent;
        public final long pointsThreshold;

        Tier(int discountPercent, long pointsThreshold) {
            this.discountPercent = discountPercent;
            this.pointsThreshold = pointsThreshold;
        }

        public static Tier forLifetimePoints(long points) {
            Tier best = STANDARD;
            for (Tier t : values()) {
                if (points >= t.pointsThreshold) {
                    best = t;
                }
            }
            return best;
        }
    }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 120)
    private String email;

    @Column(nullable = false, length = 120)
    private String fullName;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private Tier tier = Tier.STANDARD;

    /** Spendable points balance. */
    private long pointsBalance;

    /** Points ever earned; drives the tier. */
    private long lifetimePoints;

    @Column(nullable = false)
    private Instant createdAt = Instant.now();

    @Version
    private long version;

    protected Customer() {
    }

    public Customer(String email, String fullName) {
        this.email = email;
        this.fullName = fullName;
    }

    /** One point per whole dollar spent; returns true when the tier changed. */
    public boolean earnPoints(long amountCents) {
        long points = amountCents / 100;
        pointsBalance += points;
        lifetimePoints += points;
        Tier next = Tier.forLifetimePoints(lifetimePoints);
        boolean changed = next != tier;
        tier = next;
        return changed;
    }

    public void reversePoints(long amountCents) {
        long points = amountCents / 100;
        pointsBalance = Math.max(0, pointsBalance - points);
        lifetimePoints = Math.max(0, lifetimePoints - points);
        tier = Tier.forLifetimePoints(lifetimePoints);
    }

    /** Used by the seeder to give the test population a realistic tier mix. */
    public void seedLifetimePoints(long points) {
        lifetimePoints = points;
        pointsBalance = points / 2;
        tier = Tier.forLifetimePoints(points);
    }

    public Long getId() {
        return id;
    }

    public String getEmail() {
        return email;
    }

    public String getFullName() {
        return fullName;
    }

    public Tier getTier() {
        return tier;
    }

    public long getPointsBalance() {
        return pointsBalance;
    }

    public long getLifetimePoints() {
        return lifetimePoints;
    }
}
