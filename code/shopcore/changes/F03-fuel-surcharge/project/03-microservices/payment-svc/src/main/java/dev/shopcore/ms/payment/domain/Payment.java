package dev.shopcore.ms.payment.domain;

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

@Entity
@Table(name = "payments", indexes = @Index(name = "ix_payment_customer_time", columnList = "customer_id, created_at"))
public class Payment {

    public enum Status { AUTHORIZED, CAPTURED, VOIDED, REFUNDED, DECLINED }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 40)
    private String orderRef;

    private long customerId;

    private long amountCents;

    /** Card network fee we pay on capture (2.9% + 30 cents). */
    private long feeCents;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 12)
    private Status status;

    @Column(length = 40)
    private String declineReason;

    @Column(length = 16)
    private String authCode;

    /** Last four characters of the card token only; the token itself is never stored. */
    @Column(length = 4)
    private String tokenLast4;

    @Column(nullable = false)
    private Instant createdAt = Instant.now();

    protected Payment() {
    }

    public static Payment authorized(String orderRef, long customerId, long amountCents, String authCode, String tokenLast4) {
        Payment p = new Payment();
        p.orderRef = orderRef;
        p.customerId = customerId;
        p.amountCents = amountCents;
        p.status = Status.AUTHORIZED;
        p.authCode = authCode;
        p.tokenLast4 = tokenLast4;
        return p;
    }

    public static Payment declined(String orderRef, long customerId, long amountCents, String reason, String tokenLast4) {
        Payment p = new Payment();
        p.orderRef = orderRef;
        p.customerId = customerId;
        p.amountCents = amountCents;
        p.status = Status.DECLINED;
        p.declineReason = reason;
        p.tokenLast4 = tokenLast4;
        return p;
    }

    public void capture() {
        if (status != Status.AUTHORIZED) {
            throw Problems.Problem.conflict("payment " + orderRef + " is " + status + ", cannot capture");
        }
        status = Status.CAPTURED;
        feeCents = amountCents * 29 / 1000 + 30;
    }

    /** Voids an authorization or refunds a capture; returns the amount given back. */
    public long reverse() {
        return switch (status) {
            case AUTHORIZED -> {
                status = Status.VOIDED;
                yield amountCents;
            }
            case CAPTURED -> {
                status = Status.REFUNDED;
                yield amountCents;
            }
            default -> 0;
        };
    }

    public String getOrderRef() {
        return orderRef;
    }

    public long getAmountCents() {
        return amountCents;
    }

    public Status getStatus() {
        return status;
    }

    public String getDeclineReason() {
        return declineReason;
    }

    public String getAuthCode() {
        return authCode;
    }

    public long getFeeCents() {
        return feeCents;
    }
}
