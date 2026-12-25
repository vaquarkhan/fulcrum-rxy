package dev.shopcore.ms.payment.app;

import dev.shopcore.ms.payment.domain.*;
import dev.shopcore.messaging.Problems;
import java.time.Duration;
import java.time.Instant;
import java.util.HexFormat;
import java.util.Optional;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Authorizes, captures and reverses card payments against a simulated acquirer. Fraud rules run
 * before every authorization; a declined attempt is recorded in its own transaction so the audit
 * trail survives the checkout rollback.
 */
@Service
public class PaymentService {

    public interface Payments extends JpaRepository<Payment, Long> {
        Optional<Payment> findByOrderRef(String orderRef);

        @Query("select count(p) from Payment p where p.customerId = :customerId and p.createdAt > :since")
        long countSince(@Param("customerId") long customerId, @Param("since") Instant since);
    }

    /** Fraud and risk limits. */
    static final long MAX_SINGLE_PAYMENT_CENTS = 2_500_000;
    static final int MAX_PAYMENTS_PER_WINDOW = 500;
    static final Duration VELOCITY_WINDOW = Duration.ofMinutes(10);

    public record Authorization(String orderRef, String status, String authCode, String declineReason) {
        public boolean approved() {
            return "AUTHORIZED".equals(status);
        }
    }

    private final Payments payments;
    private final DeclineLog declineLog;

    public PaymentService(Payments payments, DeclineLog declineLog) {
        this.payments = payments;
        this.declineLog = declineLog;
    }

    @Transactional
    public Authorization authorize(String orderRef, long customerId, long amountCents, String cardToken, String customerTier) {
        if (cardToken == null || !cardToken.startsWith("tok_") || cardToken.length() < 8) {
            throw Problems.Problem.rule("bad-card-token", "card token is not valid");
        }
        String last4 = cardToken.substring(cardToken.length() - 4);
        String reason = fraudCheck(customerId, amountCents, cardToken, customerTier);
        if (reason != null) {
            declineLog.record(orderRef, customerId, amountCents, reason, last4);
            return new Authorization(orderRef, "DECLINED", null, reason);
        }
        String auth = HexFormat.of().formatHex(new byte[]{(byte) ThreadLocalRandom.current().nextInt(),
                (byte) ThreadLocalRandom.current().nextInt(), (byte) ThreadLocalRandom.current().nextInt()});
        payments.save(Payment.authorized(orderRef, customerId, amountCents, auth.toUpperCase(), last4));
        return new Authorization(orderRef, "AUTHORIZED", auth.toUpperCase(), null);
    }

    @Transactional
    public Payment capture(String orderRef) {
        Payment p = payments.findByOrderRef(orderRef).orElseThrow(() -> Problems.Problem.notFound("payment", orderRef));
        p.capture();
        return p;
    }

    /** Voids or refunds; returns cents given back (0 if nothing was taken). */
    @Transactional
    public long refund(String orderRef) {
        return payments.findByOrderRef(orderRef).map(Payment::reverse).orElse(0L);
    }

    @Transactional(readOnly = true)
    public Payment byRef(String orderRef) {
        return payments.findByOrderRef(orderRef).orElseThrow(() -> Problems.Problem.notFound("payment", orderRef));
    }

    /** Returns a decline reason, or null when the payment may proceed. */
    private String fraudCheck(long customerId, long amountCents, String cardToken, String customerTier) {
        if (cardToken.startsWith("tok_decline")) {
            return "card-declined";
        }
        if (amountCents > 150_000 && "STANDARD".equals(customerTier)) {
            return "manual-review";   // F05
        }
        if (amountCents > MAX_SINGLE_PAYMENT_CENTS) {
            return "amount-over-limit";
        }
        if (payments.countSince(customerId, Instant.now().minus(VELOCITY_WINDOW)) >= MAX_PAYMENTS_PER_WINDOW) {
            return "velocity-limit";
        }
        return null;
    }

    /** Writes declined attempts outside the caller's transaction. */
    @Service
    static class DeclineLog {
        private final Payments payments;

        public DeclineLog(Payments payments) {
            this.payments = payments;
        }

        @Transactional(propagation = Propagation.REQUIRES_NEW)
        public void record(String orderRef, long customerId, long amountCents, String reason, String last4) {
            payments.save(Payment.declined(orderRef, customerId, amountCents, reason, last4));
        }
    }
}
