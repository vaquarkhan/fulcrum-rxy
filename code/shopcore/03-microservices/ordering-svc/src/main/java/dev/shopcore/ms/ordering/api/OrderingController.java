package dev.shopcore.ms.ordering.api;

import dev.shopcore.ms.ordering.app.CartService;
import dev.shopcore.ms.ordering.app.CheckoutService;
import dev.shopcore.ms.ordering.app.OrderService;
import dev.shopcore.ms.ordering.domain.Cart;
import dev.shopcore.ms.ordering.domain.Order;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

/** The shopper-facing API: same paths and JSON as the monolith, so one load test drives every build. */
@RestController
class OrderingController {

    record OpenRequest(@Min(1) long customerId) {
    }

    record LineRequest(@Min(1) long variantId, @Min(1) @Max(100) int qty) {
    }

    record QtyRequest(@Min(0) @Max(100) int qty) {
    }

    record CheckoutBody(@Min(1) long cartId, Long addressId, @Size(max = 20) String couponCode,
                        @NotBlank @Pattern(regexp = "tok_[A-Za-z0-9_]{4,60}") String cardToken,
                        @Size(max = 140) String giftMessage) {
    }

    record LineView(long id, long variantId, int qty) {
    }

    record CartView(long id, long customerId, String status, List<LineView> lines) {
        static CartView of(Cart c) {
            return new CartView(c.getId(), c.getCustomerId(), c.getStatus().name(),
                    c.getLines().stream().map(l -> new LineView(l.getId() == null ? 0 : l.getId(), l.getVariantId(), l.getQty())).toList());
        }
    }

    private final CartService carts;
    private final CheckoutService checkout;
    private final OrderService orders;

    OrderingController(CartService carts, CheckoutService checkout, OrderService orders) {
        this.carts = carts;
        this.checkout = checkout;
        this.orders = orders;
    }

    @PostMapping("/carts")
    @ResponseStatus(HttpStatus.CREATED)
    CartView open(@Valid @RequestBody OpenRequest req) {
        return CartView.of(carts.open(req.customerId()));
    }

    @GetMapping("/carts/{id}")
    CartView cart(@PathVariable long id) {
        return CartView.of(carts.get(id));
    }

    @PostMapping("/carts/{id}/lines")
    CartView add(@PathVariable long id, @Valid @RequestBody LineRequest req) {
        return CartView.of(carts.addLine(id, req.variantId(), req.qty()));
    }

    @PatchMapping("/carts/{id}/lines/{lineId}")
    CartView qty(@PathVariable long id, @PathVariable long lineId, @Valid @RequestBody QtyRequest req) {
        return CartView.of(carts.changeQty(id, lineId, req.qty()));
    }

    @DeleteMapping("/carts/{id}/lines/{lineId}")
    CartView remove(@PathVariable long id, @PathVariable long lineId) {
        return CartView.of(carts.removeLine(id, lineId));
    }

    @PostMapping("/checkout")
    @ResponseStatus(HttpStatus.CREATED)
    CheckoutService.CheckoutResult checkout(@Valid @RequestBody CheckoutBody body) {
        return checkout.checkout(new CheckoutService.CheckoutRequest(body.cartId(), body.addressId(), body.couponCode(),
                body.cardToken(), body.giftMessage()));
    }

    static Map<String, Object> view(Order o) {
        return Map.of("id", o.getId(), "orderRef", o.getOrderRef(), "status", o.getStatus().name(),
                "totalCents", o.getTotalCents(), "customerId", o.getCustomerId(), "lines", o.getLines().size());
    }

    @GetMapping("/orders/{id}")
    Map<String, Object> order(@PathVariable long id) {
        return view(orders.get(id));
    }

    @GetMapping("/customers/{customerId}/orders")
    List<Map<String, Object>> history(@PathVariable long customerId, @RequestParam(defaultValue = "20") int limit) {
        return orders.history(customerId, limit).stream().map(OrderingController::view).toList();
    }

    /** F07: the tracking number kept from ShipmentShipped. */
    @GetMapping("/orders/{id}/tracking")
    List<String> tracking(@PathVariable long id) {
        String t = orders.get(id).getTrackingNo();
        return t == null ? List.of() : List.of(t);
    }

    @PostMapping("/orders/{id}/cancel")
    Map<String, Object> cancel(@PathVariable long id) {
        return view(orders.cancel(id));
    }
}
