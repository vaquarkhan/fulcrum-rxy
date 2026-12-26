package dev.shopcore.monolith.cart;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/carts")
class CartController {

    record OpenRequest(@Min(1) long customerId) {
    }

    record LineRequest(@Min(1) long variantId, @Min(1) @Max(100) int qty) {
    }

    record QtyRequest(@Min(0) @Max(100) int qty) {
    }

    record LineView(long id, long variantId, int qty) {
    }

    record CartView(long id, long customerId, String status, List<LineView> lines) {
        static CartView of(Cart c) {
            return new CartView(c.getId(), c.getCustomerId(), c.getStatus().name(),
                    c.getLines().stream().map(l -> new LineView(l.getId() == null ? 0 : l.getId(), l.getVariantId(), l.getQty())).toList());
        }
    }

    private final CartService service;

    CartController(CartService service) {
        this.service = service;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    CartView open(@Valid @RequestBody OpenRequest req) {
        return CartView.of(service.open(req.customerId()));
    }

    @GetMapping("/{id}")
    CartView get(@PathVariable long id) {
        return CartView.of(service.get(id));
    }

    @PostMapping("/{id}/lines")
    CartView add(@PathVariable long id, @Valid @RequestBody LineRequest req) {
        return CartView.of(service.addLine(id, req.variantId(), req.qty()));
    }

    @PatchMapping("/{id}/lines/{lineId}")
    CartView qty(@PathVariable long id, @PathVariable long lineId, @Valid @RequestBody QtyRequest req) {
        return CartView.of(service.changeQty(id, lineId, req.qty()));
    }

    @DeleteMapping("/{id}/lines/{lineId}")
    CartView remove(@PathVariable long id, @PathVariable long lineId) {
        return CartView.of(service.removeLine(id, lineId));
    }
}
