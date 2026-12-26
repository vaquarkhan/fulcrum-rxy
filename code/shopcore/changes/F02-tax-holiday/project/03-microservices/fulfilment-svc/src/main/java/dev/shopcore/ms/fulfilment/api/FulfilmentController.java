package dev.shopcore.ms.fulfilment.api;

import dev.shopcore.ms.fulfilment.app.FulfilmentService;
import dev.shopcore.ms.fulfilment.domain.FulfilmentModel;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class FulfilmentController {

    record RepriceRequest(long baseCents, long perKgCents) {
    }

    private final FulfilmentService service;

    FulfilmentController(FulfilmentService service) {
        this.service = service;
    }

    static List<Map<String, Object>> view(List<FulfilmentModel.Shipment> list) {
        return list.stream().map(s -> Map.<String, Object>of("id", s.getId(), "orderRef", s.getOrderRef(),
                "status", s.getStatus().name(), "carrier", s.getCarrierCode(), "etaDays", s.getEtaDays(),
                "trackingNo", s.getTrackingNo() == null ? "" : s.getTrackingNo())).toList();
    }

    @GetMapping("/rate-card")
    List<FulfilmentService.RateCardEntry> rateCard() {
        return service.rateCard();
    }

    @PutMapping("/carriers/{code}")
    FulfilmentService.RateCardEntry reprice(@PathVariable String code, @RequestBody RepriceRequest req) {
        return service.reprice(code, req.baseCents(), req.perKgCents());
    }

    @GetMapping("/shipments/{ref}")
    List<Map<String, Object>> get(@PathVariable String ref) {
        return view(service.forOrder(ref));
    }

    @PostMapping("/shipments/{ref}/ship")
    List<Map<String, Object>> ship(@PathVariable String ref, @RequestParam long customerId) {
        return view(service.ship(ref, customerId));
    }
}
