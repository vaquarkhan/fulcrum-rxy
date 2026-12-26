package dev.shopcore.monolith.payment;

import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
class PaymentController {
    private final PaymentService service;

    PaymentController(PaymentService service) {
        this.service = service;
    }

    @GetMapping("/payments/{orderRef}")
    Map<String, Object> get(@PathVariable String orderRef) {
        Payment p = service.byRef(orderRef);
        return Map.of("orderRef", p.getOrderRef(), "status", p.getStatus().name(), "amountCents", p.getAmountCents(),
                "feeCents", p.getFeeCents());
    }
}
