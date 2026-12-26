package dev.shopcore.dm.shipping;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.fulfilment.FulfilmentModel;
import dev.shopcore.platform.ordering.Order;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Remote;
import dev.shopcore.platform.shared.SharedRepositories;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class ShippingApplication {
    public static void main(String[] args) {
        SpringApplication.run(ShippingApplication.class, args);
    }
}

@Service
class ShippingService {
    private final SharedRepositories.Carriers carriers;
    private final SharedRepositories.Shipments shipments;
    private final SharedRepositories.Orders orders;
    private final Remote remote;

    ShippingService(SharedRepositories.Carriers carriers, SharedRepositories.Shipments shipments,
                    SharedRepositories.Orders orders, Remote remote) {
        this.carriers = carriers;
        this.shipments = shipments;
        this.orders = orders;
        this.remote = remote;
    }

    @Transactional(readOnly = true)
    Dtos.ShippingQuote quote(Dtos.ShippingQuoteRequest req) {
        return carriers.findAll().stream().map(c -> {
            long cents = 0;
            int eta = 0;
            for (Dtos.Parcel p : req.parcels()) {
                int zone = p.fromRegion().equals(req.toRegion()) ? 1 : 2;
                cents += c.price(p.weightGrams(), zone);
                eta = Math.max(eta, c.etaDays(zone));
            }
            return new Dtos.ShippingQuote(c.getCode(), cents, eta);
        }).min(Comparator.comparingLong(Dtos.ShippingQuote::cents))
                .orElseThrow(() -> new Errors.BusinessRule("no-carrier", "no carrier configured"));
    }

    @Transactional
    List<FulfilmentModel.Shipment> allocate(Dtos.AllocateRequest req) {
        FulfilmentModel.Carrier carrier = carriers.findById(req.carrierCode())
                .orElseThrow(() -> new Errors.NotFound("carrier", req.carrierCode()));
        Map<Long, int[]> byWarehouse = new LinkedHashMap<>();
        Map<Long, String> regionOf = new LinkedHashMap<>();
        for (Dtos.AllocatedLine l : req.lines()) {
            int[] acc = byWarehouse.computeIfAbsent(l.warehouseId(), k -> new int[2]);
            acc[0] += l.qty();
            acc[1] += l.qty() * l.unitWeightGrams();
            regionOf.put(l.warehouseId(), l.warehouseRegion());
        }
        return shipments.saveAll(byWarehouse.entrySet().stream()
                .map(e -> new FulfilmentModel.Shipment(req.orderRef(), e.getKey(), req.carrierCode(), e.getValue()[0], e.getValue()[1],
                        carrier.etaDays(regionOf.get(e.getKey()).equals(req.toRegion()) ? 1 : 2)))
                .toList());
    }

    /** Hand-over to the carrier: four synchronous calls to other services, no shared transaction. */
    @Transactional
    List<FulfilmentModel.Shipment> ship(String ref) {
        List<FulfilmentModel.Shipment> list = shipments.findByOrderRefOrderById(ref);
        if (list.isEmpty()) {
            throw new Errors.NotFound("shipments for order", ref);
        }
        remote.postNoBody("dm-inventory", "/reservations/{ref}/commit", null, ref);
        remote.postNoBody("dm-payment", "/payments/{ref}/capture", null, ref);
        String tracking = null;
        for (FulfilmentModel.Shipment s : list) {
            tracking = "1Z" + Long.toString(ThreadLocalRandom.current().nextLong(1L << 40, 1L << 48), 36).toUpperCase();
            s.ship(tracking);
        }
        remote.postNoBody("dm-order", "/orders/{ref}/advance", new Dtos.AdvanceRequest("SHIPPED"), ref);
        Order o = orders.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("order", ref));   // reads order-svc's table
        remote.postNoBody("dm-notification", "/notifications",
                new Dtos.NotifyRequest(o.getCustomerId(), "order-shipped", Map.of("ref", ref, "tracking", tracking)));
        return list;
    }

    @Transactional
    void cancel(String ref) {
        shipments.findByOrderRefOrderById(ref).forEach(FulfilmentModel.Shipment::cancel);
    }

    @Transactional(readOnly = true)
    List<FulfilmentModel.Shipment> forOrder(String ref) {
        return shipments.findByOrderRefOrderById(ref);
    }
}

@RestController
class ShippingController {
    private final ShippingService service;

    ShippingController(ShippingService service) {
        this.service = service;
    }

    static List<Map<String, Object>> view(List<FulfilmentModel.Shipment> list) {
        return list.stream().map(s -> Map.<String, Object>of("id", s.getId(), "orderRef", s.getOrderRef(),
                "status", s.getStatus().name(), "carrier", s.getCarrierCode(), "etaDays", s.getEtaDays(),
                "trackingNo", s.getTrackingNo() == null ? "" : s.getTrackingNo())).toList();
    }

    @PostMapping("/shipping/quote")
    Dtos.ShippingQuote quote(@RequestBody Dtos.ShippingQuoteRequest req) {
        return service.quote(req);
    }

    @PostMapping("/shipments/allocate")
    List<Map<String, Object>> allocate(@RequestBody Dtos.AllocateRequest req) {
        return view(service.allocate(req));
    }

    @PostMapping("/shipments/{ref}/ship")
    List<Map<String, Object>> ship(@PathVariable String ref) {
        return view(service.ship(ref));
    }

    @PostMapping("/shipments/{ref}/cancel")
    void cancel(@PathVariable String ref) {
        service.cancel(ref);
    }

    @GetMapping("/shipments/{ref}")
    List<Map<String, Object>> get(@PathVariable String ref) {
        return view(service.forOrder(ref));
    }
}
