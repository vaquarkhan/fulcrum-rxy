package dev.shopcore.ms.catalog.api;

import dev.shopcore.ms.catalog.app.CatalogService;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
class CatalogController {
    private final CatalogService service;

    CatalogController(CatalogService service) {
        this.service = service;
    }

    @GetMapping("/products")
    List<Map<String, Object>> search(@RequestParam(required = false) String q, @RequestParam(required = false) Long category,
                                     @RequestParam(defaultValue = "0") int page) {
        return service.search(q, category, Math.max(0, page), 20)
                .map(p -> Map.<String, Object>of("id", p.getId(), "name", p.getName(), "brand", p.getBrand())).getContent();
    }

    @GetMapping("/variants/{id}")
    CatalogService.VariantData variant(@PathVariable long id) {
        return service.variant(id);
    }

    @PostMapping("/products/{id}/retire")
    void retire(@PathVariable long id) {
        service.retire(id);
    }

    @GetMapping("/variants/snapshot")
    List<CatalogService.VariantData> snapshot(@RequestParam(defaultValue = "0") int page,
                                              @RequestParam(defaultValue = "1000") int size) {
        return service.snapshot(Math.max(0, page), Math.max(1, size));
    }
}
