package dev.shopcore.ms.customer.api;

import dev.shopcore.ms.customer.app.CustomerService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class CustomerController {

    record RegisterRequest(@NotBlank @Email @Size(max = 120) String email, @NotBlank @Size(max = 120) String fullName) {
    }

    record AddressRequest(@NotBlank @Size(max = 120) String line1, @NotBlank @Size(max = 60) String city,
                          @NotBlank @Pattern(regexp = "[A-Za-z]{2}") String region,
                          @NotBlank @Pattern(regexp = "[0-9A-Za-z -]{3,10}") String postalCode, boolean makeDefault) {
    }

    private final CustomerService service;

    CustomerController(CustomerService service) {
        this.service = service;
    }

    @PostMapping("/customers")
    @ResponseStatus(HttpStatus.CREATED)
    CustomerService.CustomerData register(@Valid @RequestBody RegisterRequest req) {
        return service.register(req.email(), req.fullName());
    }

    @GetMapping("/customers/{id}")
    CustomerService.CustomerData get(@PathVariable long id) {
        return service.get(id);
    }

    @PostMapping("/customers/{id}/addresses")
    @ResponseStatus(HttpStatus.CREATED)
    CustomerService.CustomerData addAddress(@PathVariable long id, @Valid @RequestBody AddressRequest req) {
        return service.addAddress(id, req.line1(), req.city(), req.region(), req.postalCode(), req.makeDefault());
    }

    @GetMapping("/customers/snapshot")
    List<CustomerService.CustomerData> snapshot(@RequestParam(defaultValue = "0") int page,
                                                @RequestParam(defaultValue = "500") int size) {
        return service.snapshot(Math.max(0, page), Math.max(1, size));
    }
}
