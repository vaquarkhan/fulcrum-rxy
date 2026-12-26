package dev.shopcore.monolith.catalog;

import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class CatalogController {

    record VariantView(long id, String sku, String size, String colour, int weightGrams, boolean active) {
        static VariantView of(Variant v) {
            return new VariantView(v.getId(), v.getSku(), v.getSize(), v.getColour(), v.getWeightGrams(), v.isActive());
        }
    }

    record ProductView(long id, String name, String brand, String description, long categoryId, String category,
                       List<VariantView> variants) {
        static ProductView of(Product p) {
            return new ProductView(p.getId(), p.getName(), p.getBrand(), p.getDescription(), p.getCategory().getId(),
                    p.getCategory().getName(), p.getVariants().stream().map(VariantView::of).toList());
        }
    }

    record ProductSummary(long id, String name, String brand) {
    }

    record PageView(List<ProductSummary> items, int page, int size, long total) {
    }

    private final CatalogService service;

    CatalogController(CatalogService service) {
        this.service = service;
    }

    @GetMapping("/products")
    PageView search(@RequestParam(required = false) String q, @RequestParam(required = false) Long category,
                    @RequestParam(defaultValue = "0") int page, @RequestParam(defaultValue = "20") int size) {
        Page<Product> p = service.search(q, category, Math.max(0, page), Math.max(1, size));
        return new PageView(p.getContent().stream().map(x -> new ProductSummary(x.getId(), x.getName(), x.getBrand())).toList(),
                p.getNumber(), p.getSize(), p.getTotalElements());
    }

    @GetMapping("/products/{id}")
    ProductView product(@PathVariable long id) {
        return ProductView.of(service.product(id));
    }

    @GetMapping("/variants/{id}")
    CatalogService.VariantInfo variant(@PathVariable long id) {
        return service.variant(id);
    }
}
