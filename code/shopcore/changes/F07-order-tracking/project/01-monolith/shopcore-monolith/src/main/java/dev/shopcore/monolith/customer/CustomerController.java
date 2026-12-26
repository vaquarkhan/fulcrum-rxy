package dev.shopcore.monolith.customer;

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
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/customers")
class CustomerController {

    record RegisterRequest(@NotBlank @Email @Size(max = 120) String email, @NotBlank @Size(max = 120) String fullName) {
    }

    record AddressRequest(@NotBlank @Size(max = 120) String line1, @NotBlank @Size(max = 60) String city,
                          @NotBlank @Pattern(regexp = "[A-Za-z]{2}") String region,
                          @NotBlank @Pattern(regexp = "[0-9A-Za-z -]{3,10}") String postalCode, boolean makeDefault) {
    }

    record CustomerView(long id, String email, String fullName, String tier, long pointsBalance, long lifetimePoints) {
        static CustomerView of(Customer c) {
            return new CustomerView(c.getId(), c.getEmail(), c.getFullName(), c.getTier().name(),
                    c.getPointsBalance(), c.getLifetimePoints());
        }
    }

    record AddressView(long id, String line1, String city, String region, String postalCode, boolean defaultShipping) {
        static AddressView of(Address a) {
            return new AddressView(a.getId(), a.getLine1(), a.getCity(), a.getRegion(), a.getPostalCode(), a.isDefaultShipping());
        }
    }

    private final CustomerService service;

    CustomerController(CustomerService service) {
        this.service = service;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    CustomerView register(@Valid @RequestBody RegisterRequest req) {
        return CustomerView.of(service.register(req.email(), req.fullName()));
    }

    @GetMapping("/{id}")
    CustomerView get(@PathVariable long id) {
        return CustomerView.of(service.get(id));
    }

    @PostMapping("/{id}/addresses")
    @ResponseStatus(HttpStatus.CREATED)
    AddressView addAddress(@PathVariable long id, @Valid @RequestBody AddressRequest req) {
        return AddressView.of(service.addAddress(id, req.line1(), req.city(), req.region(), req.postalCode(), req.makeDefault()));
    }

    @GetMapping("/{id}/addresses")
    List<AddressView> addresses(@PathVariable long id) {
        return service.addresses(id).stream().map(AddressView::of).toList();
    }
}
