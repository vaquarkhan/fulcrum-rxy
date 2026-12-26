package dev.shopcore.dm.payment;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.payment.Payment;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Remote;
import dev.shopcore.platform.shared.SharedRepositories;
import java.util.HexFormat;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class PaymentApplication {
    public static void main(String[] args) {
        SpringApplication.run(PaymentApplication.class, args);
    }
}

@RestController
class PaymentController {
    private final SharedRepositories.Payments payments;
    private final Remote remote;

    PaymentController(SharedRepositories.Payments payments, Remote remote) {
        this.payments = payments;
        this.remote = remote;
    }

    /** Asks dm-fraud first (a second synchronous hop inside the checkout), then authorizes. */
    @PostMapping("/payments/authorize")
    @Transactional
    Dtos.Authorization authorize(@RequestBody Dtos.AuthorizeRequest req) {
        if (req.cardToken() == null || !req.cardToken().startsWith("tok_") || req.cardToken().length() < 8) {
            throw new Errors.BusinessRule("bad-card-token", "card token is not valid");
        }
        String last4 = req.cardToken().substring(req.cardToken().length() - 4);
        Dtos.FraudVerdict verdict = remote.post("dm-fraud", "/fraud/check",
                new Dtos.FraudCheckRequest(req.customerId(), req.amountCents(), req.cardToken()), Dtos.FraudVerdict.class);
        if (!verdict.allow()) {
            payments.save(Payment.declined(req.orderRef(), req.customerId(), req.amountCents(), verdict.reason(), last4));
            return new Dtos.Authorization(req.orderRef(), "DECLINED", null, verdict.reason());
        }
        String auth = HexFormat.of().formatHex(new byte[]{(byte) ThreadLocalRandom.current().nextInt(),
                (byte) ThreadLocalRandom.current().nextInt(), (byte) ThreadLocalRandom.current().nextInt()}).toUpperCase();
        payments.save(Payment.authorized(req.orderRef(), req.customerId(), req.amountCents(), auth, last4));
        return new Dtos.Authorization(req.orderRef(), "AUTHORIZED", auth, null);
    }

    @PostMapping("/payments/{ref}/capture")
    @Transactional
    void capture(@PathVariable String ref) {
        payments.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("payment", ref)).capture();
    }

    @PostMapping("/payments/{ref}/refund")
    @Transactional
    Map<String, Object> refund(@PathVariable String ref) {
        long cents = payments.findByOrderRef(ref).map(Payment::reverse).orElse(0L);
        return Map.of("orderRef", ref, "refundedCents", cents);
    }

    @GetMapping("/payments/{ref}")
    @Transactional(readOnly = true)
    Map<String, Object> get(@PathVariable String ref) {
        Payment p = payments.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("payment", ref));
        return Map.of("orderRef", ref, "status", p.getStatus().name(), "amountCents", p.getAmountCents(), "feeCents", p.getFeeCents());
    }
}
