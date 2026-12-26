package dev.shopcore.monolith.customer;

import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.common.Events;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

@Service
public class CustomerService {
    private static final Logger log = LoggerFactory.getLogger(CustomerService.class);

    private final CustomerRepositories.Customers customers;
    private final CustomerRepositories.Addresses addresses;

    CustomerService(CustomerRepositories.Customers customers, CustomerRepositories.Addresses addresses) {
        this.customers = customers;
        this.addresses = addresses;
    }

    @Transactional
    public Customer register(String email, String fullName) {
        String normalized = email.trim().toLowerCase();
        customers.findByEmail(normalized).ifPresent(c -> {
            throw new Errors.Conflict("email already registered");
        });
        return customers.save(new Customer(normalized, fullName.trim()));
    }

    @Transactional(readOnly = true)
    public Customer get(long id) {
        return customers.findById(id).orElseThrow(() -> new Errors.NotFound("customer", id));
    }

    @Transactional
    public Address addAddress(long customerId, String line1, String city, String region, String postalCode, boolean makeDefault) {
        Customer c = get(customerId);
        List<Address> existing = addresses.findByCustomerIdOrderByIdAsc(customerId);
        boolean isDefault = makeDefault || existing.isEmpty();
        if (isDefault) {
            existing.forEach(Address::clearDefault);
        }
        return addresses.save(new Address(c, line1, city, region.toUpperCase(), postalCode, isDefault));
    }

    @Transactional(readOnly = true)
    public List<Address> addresses(long customerId) {
        get(customerId);
        return addresses.findByCustomerIdOrderByIdAsc(customerId);
    }

    /** The address to ship to: the one asked for (must belong to the customer) or the default. */
    @Transactional(readOnly = true)
    public Address shippingAddress(long customerId, Long addressId) {
        List<Address> list = addresses.findByCustomerIdOrderByIdAsc(customerId);
        return list.stream()
                .filter(a -> addressId == null ? a.isDefaultShipping() : a.getId().equals(addressId))
                .findFirst()
                .orElseThrow(() -> new Errors.BusinessRule("no-shipping-address", "customer has no such shipping address"));
    }

    private Customer locked(long id) {
        return customers.lockById(id).orElseThrow(() -> new Errors.NotFound("customer", id));
    }

    /** Loyalty points are earned after the order commits, in their own transaction. */
    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onOrderPlaced(Events.OrderPlaced e) {
        Customer c = locked(e.customerId());
        if (c.earnPoints(e.totalCents())) {
            log.info("customer {} moved to tier {}", c.getId(), c.getTier());
        }
    }

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void onOrderCancelled(Events.OrderCancelled e) {
        locked(e.customerId()).reversePoints(e.refundCents());
    }
}
