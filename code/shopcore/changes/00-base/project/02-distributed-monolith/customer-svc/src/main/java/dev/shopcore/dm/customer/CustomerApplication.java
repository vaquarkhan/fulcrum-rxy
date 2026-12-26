package dev.shopcore.dm.customer;

import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.customer.Address;
import dev.shopcore.platform.customer.Customer;
import dev.shopcore.platform.customer.CustomerRepositories;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class CustomerApplication {
    public static void main(String[] args) {
        SpringApplication.run(CustomerApplication.class, args);
    }
}

@RestController
class CustomerController {

    record RegisterRequest(@NotBlank @Email String email, @NotBlank String fullName) {
    }

    record AddressRequest(@NotBlank String line1, @NotBlank String city, @NotBlank String region,
                          @NotBlank String postalCode, boolean makeDefault) {
    }

    private final CustomerRepositories.Customers customers;
    private final CustomerRepositories.Addresses addresses;

    CustomerController(CustomerRepositories.Customers customers, CustomerRepositories.Addresses addresses) {
        this.customers = customers;
        this.addresses = addresses;
    }

    static Dtos.CustomerInfo info(Customer c) {
        return new Dtos.CustomerInfo(c.getId(), c.getEmail(), c.getFullName(), c.getTier().name(), c.getTier().discountPercent);
    }

    @PostMapping("/customers")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    Dtos.CustomerInfo register(@Valid @RequestBody RegisterRequest req) {
        String email = req.email().trim().toLowerCase();
        customers.findByEmail(email).ifPresent(c -> {
            throw new Errors.Conflict("email already registered");
        });
        return info(customers.save(new Customer(email, req.fullName().trim())));
    }

    @GetMapping("/customers/{id}")
    @Transactional(readOnly = true)
    Dtos.CustomerInfo get(@PathVariable long id) {
        return info(customers.findById(id).orElseThrow(() -> new Errors.NotFound("customer", id)));
    }

    @PostMapping("/customers/{id}/addresses")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    Dtos.ShippingAddress addAddress(@PathVariable long id, @Valid @RequestBody AddressRequest req) {
        Customer c = customers.findById(id).orElseThrow(() -> new Errors.NotFound("customer", id));
        List<Address> existing = addresses.findByCustomerIdOrderByIdAsc(id);
        boolean isDefault = req.makeDefault() || existing.isEmpty();
        if (isDefault) {
            existing.forEach(Address::clearDefault);
        }
        Address a = addresses.save(new Address(c, req.line1(), req.city(), req.region().toUpperCase(), req.postalCode(), isDefault));
        return new Dtos.ShippingAddress(a.getId(), a.getLine1(), a.getCity(), a.getRegion(), a.getPostalCode());
    }

    @GetMapping("/customers/{id}/shipping-address")
    @Transactional(readOnly = true)
    Dtos.ShippingAddress shippingAddress(@PathVariable long id, @RequestParam(required = false) Long addressId) {
        return addresses.findByCustomerIdOrderByIdAsc(id).stream()
                .filter(a -> addressId == null ? a.isDefaultShipping() : a.getId().equals(addressId))
                .findFirst()
                .map(a -> new Dtos.ShippingAddress(a.getId(), a.getLine1(), a.getCity(), a.getRegion(), a.getPostalCode()))
                .orElseThrow(() -> new Errors.BusinessRule("no-shipping-address", "customer has no such shipping address"));
    }

    /** Loyalty points: called synchronously by checkout and by order cancellation. */
    @PostMapping("/customers/{id}/points")
    @Transactional
    Dtos.CustomerInfo points(@PathVariable long id, @RequestBody Dtos.PointsRequest req) {
        Customer c = customers.lockById(id).orElseThrow(() -> new Errors.NotFound("customer", id));
        if (req.reverse()) {
            c.reversePoints(req.amountCents());
        } else {
            c.earnPoints(req.amountCents());
        }
        return info(c);
    }
}
