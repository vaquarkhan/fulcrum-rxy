package dev.shopcore.ms.catalog.app;

import dev.shopcore.messaging.EventPublisher;
import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.catalog.domain.CatalogRepositories;
import dev.shopcore.ms.catalog.domain.Product;
import dev.shopcore.ms.catalog.domain.Variant;
import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CatalogService {

    /** The part of a variant other contexts may rely on (published as VariantUpserted). */
    public record VariantData(long variantId, String sku, long productId, String productName, long categoryId,
                              String taxClass, int weightGrams, boolean active) {
        static VariantData of(Variant v) {
            Product p = v.getProduct();
            return new VariantData(v.getId(), v.getSku(), p.getId(), p.getName(), p.getCategory().getId(),
                    p.getCategory().getTaxClass().name(), v.getWeightGrams(), v.isActive());
        }
    }

    private final CatalogRepositories.Products products;
    private final CatalogRepositories.Variants variants;
    private final EventPublisher events;

    CatalogService(CatalogRepositories.Products products, CatalogRepositories.Variants variants, EventPublisher events) {
        this.products = products;
        this.variants = variants;
        this.events = events;
    }

    @Transactional(readOnly = true)
    public Page<Product> search(String q, Long categoryId, int page, int size) {
        return products.search(q == null || q.isBlank() ? null : q.trim(), categoryId,
                PageRequest.of(page, Math.min(size, 100), Sort.by("id")));
    }

    @Transactional(readOnly = true)
    public VariantData variant(long id) {
        return variants.findAllWithProduct(List.of(id)).stream().findFirst().map(VariantData::of)
                .orElseThrow(() -> Problems.Problem.notFound("variant", id));
    }

    /** Stops selling a product; subscribers learn it through VariantUpserted(active=false). */
    @Transactional
    public void retire(long productId) {
        Product p = products.findById(productId).orElseThrow(() -> Problems.Problem.notFound("product", productId));
        p.retire();
        p.getVariants().forEach(v -> events.publish("VariantUpserted", VariantData.of(v)));
    }

    @Transactional(readOnly = true)
    public List<VariantData> snapshot(int page, int size) {
        List<Long> ids = variants.findAll(PageRequest.of(page, Math.min(size, 1000), Sort.by("id"))).map(Variant::getId).getContent();
        return ids.isEmpty() ? List.of() : variants.findAllWithProduct(ids).stream().map(VariantData::of).toList();
    }
}
