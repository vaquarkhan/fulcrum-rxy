package dev.shopcore.dm.catalog;

import dev.shopcore.platform.catalog.CatalogRepositories;
import dev.shopcore.platform.catalog.Product;
import dev.shopcore.platform.catalog.Variant;
import dev.shopcore.platform.common.Errors;
import dev.shopcore.platform.shared.Dtos;
import dev.shopcore.platform.shared.PlatformConfig;
import java.util.List;
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@Import(PlatformConfig.class)
public class CatalogApplication {
    public static void main(String[] args) {
        SpringApplication.run(CatalogApplication.class, args);
    }
}

@RestController
class CatalogController {
    private final CatalogRepositories.Products products;
    private final CatalogRepositories.Variants variants;

    CatalogController(CatalogRepositories.Products products, CatalogRepositories.Variants variants) {
        this.products = products;
        this.variants = variants;
    }

    /** One variant per call: checkout calls this once per cart line. */
    @GetMapping("/variants/{id}")
    @Transactional(readOnly = true)
    Dtos.VariantInfo variant(@PathVariable long id) {
        Variant v = variants.findAllWithProduct(List.of(id)).stream().findFirst()
                .orElseThrow(() -> new Errors.NotFound("variant", id));
        if (!v.isActive()) {
            throw new Errors.BusinessRule("variant-retired", "variant " + id + " is no longer sold");
        }
        Product p = v.getProduct();
        return new Dtos.VariantInfo(v.getId(), v.getSku(), p.getId(), p.getName(), p.getCategory().getId(),
                p.getCategory().getTaxClass().name(), v.getWeightGrams(), v.isActive());
    }

    @GetMapping("/products")
    @Transactional(readOnly = true)
    List<Map<String, Object>> search(@RequestParam(required = false) String q, @RequestParam(required = false) Long category,
                                     @RequestParam(defaultValue = "0") int page) {
        return products.search(q == null || q.isBlank() ? null : q, category, PageRequest.of(Math.max(0, page), 20, Sort.by("id")))
                .map(p -> Map.<String, Object>of("id", p.getId(), "name", p.getName(), "brand", p.getBrand())).getContent();
    }
}
