package dev.shopcore.dm.checkout;

import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class CheckoutApplication {
    public static void main(String[] args) {
        SpringApplication.run(CheckoutApplication.class, args);
    }
}

@RestController
class CheckoutController {

    record CheckoutBody(@Min(1) long cartId, Long addressId, @Size(max = 20) String couponCode,
                        @NotBlank @Pattern(regexp = "tok_[A-Za-z0-9_]{4,60}") String cardToken,
                        @Size(max = 140) String giftMessage) {
    }

    private final CheckoutService service;

    CheckoutController(CheckoutService service) {
        this.service = service;
    }

    @PostMapping("/checkout")
    @ResponseStatus(HttpStatus.CREATED)
    Dtos.CheckoutResult checkout(@Valid @RequestBody CheckoutBody body) {
        return service.checkout(new Dtos.CheckoutRequest(body.cartId(), body.addressId(), body.couponCode(), body.cardToken(), body.giftMessage()));
    }
}
