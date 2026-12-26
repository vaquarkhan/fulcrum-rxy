package dev.shopcore.ms.customer.app;

import dev.shopcore.messaging.EventPublisher;
import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.customer.domain.Address;
import dev.shopcore.ms.customer.domain.Customer;
import dev.shopcore.ms.customer.domain.CustomerRepositories;
import java.util.List;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CustomerService {

    /** What other contexts may know about a customer (published as CustomerUpserted). */
    public record AddressData(long id, String line1, String city, String region, String postalCode, boolean defaultShipping) {
    }

    public record CustomerData(long customerId, String email, String fullName, String tier, int loyaltyPercent,
                               List<AddressData> addresses) {
    }

    private final CustomerRepositories.Customers customers;
    private final CustomerRepositories.Addresses addresses;
    private final EventPublisher events;

    CustomerService(CustomerRepositories.Customers customers, CustomerRepositories.Addresses addresses, EventPublisher events) {
        this.customers = customers;
        this.addresses = addresses;
        this.events = events;
    }

    @Transactional
    public CustomerData register(String email, String fullName) {
        String normalized = email.trim().toLowerCase();
        customers.findByEmail(normalized).ifPresent(c -> {
            throw Problems.Problem.conflict("email already registered");
        });
        Customer c = customers.save(new Customer(normalized, fullName.trim()));
        return publish(c);
    }

    @Transactional(readOnly = true)
    public CustomerData get(long id) {
        return data(find(id));
    }

    @Transactional
    public CustomerData addAddress(long customerId, String line1, String city, String region, String postalCode, boolean makeDefault) {
        Customer c = find(customerId);
        List<Address> existing = addresses.findByCustomerIdOrderByIdAsc(customerId);
        boolean isDefault = makeDefault || existing.isEmpty();
        if (isDefault) {
            existing.forEach(Address::clearDefault);
        }
        addresses.save(new Address(c, line1, city, region.toUpperCase(), postalCode, isDefault));
        return publish(c);
    }

    /** OrderPlaced: earn points; a tier change is published so ordering prices the next order right. */
    @Transactional
    public void earn(long customerId, long amountCents) {
        Customer c = locked(customerId);
        if (c.earnPoints(amountCents)) {
            publish(c);
        }
    }

    @Transactional
    public void reverse(long customerId, long amountCents) {
        Customer c = locked(customerId);
        Customer.Tier before = c.getTier();
        c.reversePoints(amountCents);
        if (c.getTier() != before) {
            publish(c);
        }
    }

    /** Paged full export, used once by subscribers to build their local copy. */
    @Transactional(readOnly = true)
    public List<CustomerData> snapshot(int page, int size) {
        return customers.findAll(PageRequest.of(page, Math.min(size, 500), Sort.by("id"))).map(this::data).getContent();
    }

    private CustomerData publish(Customer c) {
        CustomerData d = data(c);
        events.publish("CustomerUpserted", d);
        return d;
    }

    private Customer locked(long id) {
        return customers.lockById(id).orElseThrow(() -> Problems.Problem.notFound("customer", id));
    }

    private Customer find(long id) {
        return customers.findById(id).orElseThrow(() -> Problems.Problem.notFound("customer", id));
    }

    private CustomerData data(Customer c) {
        List<AddressData> list = addresses.findByCustomerIdOrderByIdAsc(c.getId()).stream()
                .map(a -> new AddressData(a.getId(), a.getLine1(), a.getCity(), a.getRegion(), a.getPostalCode(), a.isDefaultShipping()))
                .toList();
        return new CustomerData(c.getId(), c.getEmail(), c.getFullName(), c.getTier().name(), c.getTier().discountPercent, list);
    }
}
