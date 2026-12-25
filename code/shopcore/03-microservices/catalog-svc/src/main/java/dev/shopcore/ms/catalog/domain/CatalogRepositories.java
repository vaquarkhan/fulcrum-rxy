package dev.shopcore.ms.catalog.domain;

import java.util.Collection;
import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public final class CatalogRepositories {
    private CatalogRepositories() {
    }

    public interface Categories extends JpaRepository<Category, Long> {
    }

    public interface Products extends JpaRepository<Product, Long> {
        @Query("""
                select p from Product p
                where p.active = true
                  and (:categoryId is null or p.category.id = :categoryId)
                  and (:q is null or lower(p.name) like lower(concat('%', :q, '%'))
                       or lower(p.brand) like lower(concat('%', :q, '%')))
                """)
        Page<Product> search(@Param("q") String q, @Param("categoryId") Long categoryId, Pageable page);
    }

    public interface Variants extends JpaRepository<Variant, Long> {
        /** Fetches product and category in the same query so checkout needs one round trip for all lines. */
        @Query("select v from Variant v join fetch v.product p join fetch p.category where v.id in :ids")
        List<Variant> findAllWithProduct(@Param("ids") Collection<Long> ids);
    }
}
