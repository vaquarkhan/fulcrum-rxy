package dev.shopcore.monolith.fulfilment;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
class FulfilmentController {

    record ShipmentView(long id, String orderRef, long warehouseId, String carrier, String status, String trackingNo, int etaDays) {
        static ShipmentView of(FulfilmentModel.Shipment s) {
            return new ShipmentView(s.getId(), s.getOrderRef(), s.getWarehouseId(), s.getCarrierCode(), s.getStatus().name(),
                    s.getTrackingNo(), s.getEtaDays());
        }
    }

    private final FulfilmentService service;

    FulfilmentController(FulfilmentService service) {
        this.service = service;
    }

    @GetMapping("/shipments/{orderRef}")
    List<ShipmentView> get(@PathVariable String orderRef) {
        return service.forOrder(orderRef).stream().map(ShipmentView::of).toList();
    }

    /** Warehouse operation: parcels for the order are handed to the carrier. */
    @PostMapping("/shipments/{orderRef}/ship")
    List<ShipmentView> ship(@PathVariable String orderRef) {
        return service.ship(orderRef).stream().map(ShipmentView::of).toList();
    }
}
