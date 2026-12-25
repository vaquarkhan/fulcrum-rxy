package dev.shopcore.ms.payment.api;

import dev.shopcore.ms.payment.app.PaymentService;
import dev.shopcore.ms.payment.domain.Payment;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class PaymentController {

    record AuthorizeRequest(@NotBlank String orderRef, @Min(1) long customerId, @Min(1) long amountCents,
                            @NotBlank String cardToken, String customerTier) {
    }

    private final PaymentService service;

    PaymentController(PaymentService service) {
        this.service = service;
    }

    /** The one payment call the checkout waits for; fraud rules run inside this service. */
    @PostMapping("/payments/authorize")
    PaymentService.Authorization authorize(@Valid @RequestBody AuthorizeRequest req) {
        return service.authorize(req.orderRef(), req.customerId(), req.amountCents(), req.cardToken(), req.customerTier());
    }

    @GetMapping("/payments/{orderRef}")
    Map<String, Object> get(@PathVariable String orderRef) {
        Payment p = service.byRef(orderRef);
        return Map.of("orderRef", p.getOrderRef(), "status", p.getStatus().name(), "amountCents", p.getAmountCents(),
                "feeCents", p.getFeeCents());
    }
}
