package dev.shopcore.dm.cart;

import dev.shopcore.platform.cart.Cart;
import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Remote;
import dev.shopcore.platform.shared.SharedRepositories;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class CartApplication {
    public static void main(String[] args) {
        SpringApplication.run(CartApplication.class, args);
    }
}

@RestController
class CartController {

    record OpenRequest(@Min(1) long customerId) {
    }

    record LineRequest(@Min(1) long variantId, @Min(1) @Max(100) int qty) {
    }

    private final SharedRepositories.Carts carts;
    private final Remote remote;

    CartController(SharedRepositories.Carts carts, Remote remote) {
        this.carts = carts;
        this.remote = remote;
    }

    static Dtos.CartView view(Cart c) {
        return new Dtos.CartView(c.getId(), c.getCustomerId(), c.getStatus().name(),
                c.getLines().stream().map(l -> new Dtos.CartLineView(l.getId() == null ? 0 : l.getId(), l.getVariantId(), l.getQty())).toList());
    }

    @PostMapping("/carts")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    Dtos.CartView open(@Valid @RequestBody OpenRequest req) {
        remote.get("dm-customer", "/customers/{id}", Dtos.CustomerInfo.class, req.customerId());   // must exist
        return view(carts.save(new Cart(req.customerId())));
    }

    @GetMapping("/carts/{id}")
    @Transactional(readOnly = true)
    Dtos.CartView get(@PathVariable long id) {
        return view(carts.findById(id).orElseThrow(() -> new Errors.NotFound("cart", id)));
    }

    @PostMapping("/carts/{id}/lines")
    @Transactional
    Dtos.CartView add(@PathVariable long id, @Valid @RequestBody LineRequest req) {
        remote.get("dm-catalog", "/variants/{id}", Dtos.VariantInfo.class, req.variantId());       // must be sellable
        Cart c = carts.findById(id).orElseThrow(() -> new Errors.NotFound("cart", id));
        c.add(req.variantId(), req.qty());
        carts.saveAndFlush(c);
        return view(c);
    }

    @PostMapping("/carts/{id}/close")
    @Transactional
    void close(@PathVariable long id) {
        carts.findById(id).orElseThrow(() -> new Errors.NotFound("cart", id)).markCheckedOut();
    }
}
