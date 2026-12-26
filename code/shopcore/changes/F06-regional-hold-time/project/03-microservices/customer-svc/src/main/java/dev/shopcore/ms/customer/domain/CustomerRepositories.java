package dev.shopcore.ms.customer.domain;

import jakarta.persistence.LockModeType;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

/** Spring Data repositories for the customer context. */
public final class CustomerRepositories {
    private CustomerRepositories() {
    }

    public interface Customers extends JpaRepository<Customer, Long> {
        Optional<Customer> findByEmail(String email);

        /** Row lock for balance updates, so concurrent orders of one customer cannot lose points. */
        @Lock(LockModeType.PESSIMISTIC_WRITE)
        @Query("select c from Customer c where c.id = :id")
        Optional<Customer> lockById(@Param("id") long id);
    }

    public interface Addresses extends JpaRepository<Address, Long> {
        List<Address> findByCustomerIdOrderByIdAsc(Long customerId);
    }
}
