package dev.shopcore.ms.pricing.api;

import dev.shopcore.ms.pricing.domain.*;
import dev.shopcore.ms.pricing.app.*;
import dev.shopcore.messaging.Problems;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class PricingController {

    record LineRequest(@Min(1) long variantId, @Min(1) long categoryId, @NotBlank String taxClass, @Min(1) @Max(100) int qty) {
    }

    record QuoteRequest(@NotBlank @Size(min = 2, max = 2) String region, @Min(0) @Max(50) int loyaltyPercent,
                        String couponCode, @NotEmpty @Size(max = 50) List<@Valid LineRequest> lines) {
    }

    private final PricingService service;

    public PricingController(PricingService service) {
        this.service = service;
    }

    @PostMapping("/pricing/quote")
    public PricingService.Quote quote(@Valid @RequestBody QuoteRequest req) {
        return service.quote(new PricingService.QuoteRequest(req.region().toUpperCase(), req.loyaltyPercent(), req.couponCode(),
                req.lines().stream().map(l -> new PricingService.QuoteLine(l.variantId(), l.categoryId(), l.taxClass(), l.qty())).toList()));
    }

    @GetMapping("/prices/{variantId}")
    public Map<String, Object> price(@PathVariable long variantId) {
        Long cents = service.listPrices(List.of(variantId)).get(variantId);
        if (cents == null) {
            throw Problems.Problem.notFound("price for variant", variantId);
        }
        return Map.of("variantId", variantId, "listPriceCents", cents, "currency", "USD");
    }
}
