package dev.shopcore.monolith.catalog;

import dev.shopcore.monolith.common.Errors;
import java.util.Collection;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CatalogService {

    /** What other contexts need to know about a variant; keeps entities inside this package. */
    public record VariantInfo(long variantId, String sku, long productId, String productName, long categoryId,
                              Category.TaxClass taxClass, int weightGrams, boolean active) {
        static VariantInfo of(Variant v) {
            Product p = v.getProduct();
            return new VariantInfo(v.getId(), v.getSku(), p.getId(), p.getName(), p.getCategory().getId(),
                    p.getCategory().getTaxClass(), v.getWeightGrams(), v.isActive());
        }
    }

    private final CatalogRepositories.Products products;
    private final CatalogRepositories.Variants variants;

    CatalogService(CatalogRepositories.Products products, CatalogRepositories.Variants variants) {
        this.products = products;
        this.variants = variants;
    }

    @Transactional(readOnly = true)
    public Page<Product> search(String q, Long categoryId, int page, int size) {
        String term = q == null || q.isBlank() ? null : q.trim();
        return products.search(term, categoryId, PageRequest.of(page, Math.min(size, 100), Sort.by("id")));
    }

    @Transactional(readOnly = true)
    public Product product(long id) {
        Product p = products.findById(id).orElseThrow(() -> new Errors.NotFound("product", id));
        p.getVariants().size();      // initialise inside the transaction
        p.getCategory().getName();
        return p;
    }

    /** Loads every requested variant in one query; unknown or retired variants are a business error. */
    @Transactional(readOnly = true)
    public Map<Long, VariantInfo> sellableVariants(Collection<Long> ids) {
        Map<Long, VariantInfo> found = variants.findAllWithProduct(ids).stream()
                .map(VariantInfo::of).collect(Collectors.toMap(VariantInfo::variantId, Function.identity()));
        for (Long id : ids) {
            VariantInfo v = found.get(id);
            if (v == null) {
                throw new Errors.NotFound("variant", id);
            }
            if (!v.active()) {
                throw new Errors.BusinessRule("variant-retired", "variant " + id + " is no longer sold");
            }
        }
        return found;
    }

    @Transactional(readOnly = true)
    public VariantInfo variant(long id) {
        return sellableVariants(java.util.List.of(id)).get(id);
    }
}
