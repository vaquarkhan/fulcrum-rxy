package dev.shopcore.dm.order;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.ordering.Order;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Remote;
import dev.shopcore.platform.shared.SharedRepositories;
import java.util.Map;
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
public class OrderApplication {
    public static void main(String[] args) {
        SpringApplication.run(OrderApplication.class, args);
    }
}

@Service
class OrderService {
    private final SharedRepositories.Orders orders;
    private final Remote remote;

    OrderService(SharedRepositories.Orders orders, Remote remote) {
        this.orders = orders;
        this.remote = remote;
    }

    @Transactional
    Dtos.OrderCreated create(Dtos.CreateOrderRequest req) {
        Dtos.ShippingAddress a = req.shipTo();
        Order o = new Order(req.orderRef(), req.customerId(), new Order.ShipTo(a.line1(), a.city(), a.region(), a.postalCode()),
                req.subtotalCents(), req.discountCents(), req.taxCents(), req.shippingCents(), req.couponCode());
        req.lines().forEach(l -> o.addLine(l.variantId(), l.sku(), l.qty(), l.unitCents(), l.discountCents(), l.taxCents()));
        o.setGiftMessage(req.giftMessage());
        o.moveTo(Order.Status.PAID);
        orders.save(o);
        return new Dtos.OrderCreated(o.getId(), o.getOrderRef(), o.getStatus().name(), o.getTotalCents());
    }

    @Transactional
    void advance(String ref, String status) {
        orders.findByOrderRef(ref).orElseThrow(() -> new Errors.NotFound("order", ref)).moveTo(Order.Status.valueOf(status));
    }

    @Transactional(readOnly = true)
    Order get(long id) {
        Order o = orders.findById(id).orElseThrow(() -> new Errors.NotFound("order", id));
        o.getLines().size();
        return o;
    }

    /**
     * Cancels before shipping. Five other services must agree, one synchronous call each, with no
     * shared transaction: if one of them is down, the order stays half-cancelled until retried.
     */
    @Transactional
    Order cancel(long id) {
        Order o = get(id);
        if (!o.cancellable()) {
            throw new Errors.Conflict("order " + o.getOrderRef() + " can no longer be cancelled (" + o.getStatus() + ")");
        }
        remote.postNoBody("dm-inventory", "/reservations/{ref}/release", null, o.getOrderRef());
        @SuppressWarnings("unchecked")
        Map<String, Object> refund = remote.post("dm-payment", "/payments/{ref}/refund", null, Map.class, o.getOrderRef());
        long refunded = ((Number) refund.get("refundedCents")).longValue();
        if (o.getCouponCode() != null) {
            remote.postNoBody("dm-promotion", "/coupons/{code}/release", null, o.getCouponCode());
        }
        remote.postNoBody("dm-shipping", "/shipments/{ref}/cancel", null, o.getOrderRef());
        remote.post("dm-customer", "/customers/{id}/points", new Dtos.PointsRequest(refunded, true), Dtos.CustomerInfo.class,
                o.getCustomerId());
        o.moveTo(Order.Status.CANCELLED);
        remote.postNoBody("dm-notification", "/notifications",
                new Dtos.NotifyRequest(o.getCustomerId(), "order-cancelled", Map.of("ref", o.getOrderRef(), "total", money(refunded))));
        return o;
    }

    static String money(long cents) {
        return String.format("$%d.%02d", cents / 100, cents % 100);
    }
}

@RestController
class OrderController {
    private final OrderService service;
    private final SharedRepositories.Shipments shipments;

    OrderController(OrderService service, SharedRepositories.Shipments shipments) {
        this.service = service;
        this.shipments = shipments;
    }

    /** F07: tracking numbers, read straight from the shipments table. */
    @GetMapping("/orders/{id}/tracking")
    java.util.List<String> tracking(@PathVariable long id) {
        return shipments.findByOrderRefOrderById(service.get(id).getOrderRef()).stream()
                .map(dev.shopcore.platform.fulfilment.FulfilmentModel.Shipment::getTrackingNo)
                .filter(java.util.Objects::nonNull).toList();
    }

    static Map<String, Object> view(Order o) {
        return Map.of("id", o.getId(), "orderRef", o.getOrderRef(), "status", o.getStatus().name(),
                "totalCents", o.getTotalCents(), "customerId", o.getCustomerId(), "lines", o.getLines().size());
    }

    @PostMapping("/orders")
    Dtos.OrderCreated create(@RequestBody Dtos.CreateOrderRequest req) {
        return service.create(req);
    }

    @PostMapping("/orders/{ref}/advance")
    void advance(@PathVariable String ref, @RequestBody Dtos.AdvanceRequest req) {
        service.advance(ref, req.status());
    }

    @GetMapping("/orders/{id}")
    Map<String, Object> get(@PathVariable long id) {
        return view(service.get(id));
    }

    @PostMapping("/orders/{id}/cancel")
    Map<String, Object> cancel(@PathVariable long id) {
        return view(service.cancel(id));
    }
}
