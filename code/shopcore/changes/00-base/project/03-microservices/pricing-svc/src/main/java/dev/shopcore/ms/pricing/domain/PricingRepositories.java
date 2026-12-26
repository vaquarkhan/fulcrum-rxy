package dev.shopcore.ms.pricing.domain;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;

public final class PricingRepositories {
    private PricingRepositories() {
    }

    public interface Prices extends JpaRepository<PricingModel.PriceEntry, Long> {
        List<PricingModel.PriceEntry> findByVariantIdIn(Collection<Long> variantIds);
    }

    public interface Promotions extends JpaRepository<PricingModel.Promotion, Long> {
        List<PricingModel.Promotion> findByActiveTrue();
    }

    public interface Coupons extends JpaRepository<PricingModel.Coupon, String> {
        @Lock(LockModeType.PESSIMISTIC_WRITE)
        @Query("select c from Coupon c where c.code = :code")
        Optional<PricingModel.Coupon> lockByCode(@Param("code") String code);

        /** Counts one use atomically; 0 rows means the coupon is used up. */
        @Modifying(flushAutomatically = true, clearAutomatically = true)
        @Query("update Coupon c set c.used = c.used + 1 where c.code = :code and c.used < c.maxUses")
        int incrementUse(@Param("code") String code);

        @Modifying(flushAutomatically = true, clearAutomatically = true)
        @Query("update Coupon c set c.used = c.used - 1 where c.code = :code and c.used > 0")
        int decrementUse(@Param("code") String code);
    }

    public interface TaxRules extends JpaRepository<PricingModel.TaxRule, Long> {
        List<PricingModel.TaxRule> findByRegion(String region);
    }
}
