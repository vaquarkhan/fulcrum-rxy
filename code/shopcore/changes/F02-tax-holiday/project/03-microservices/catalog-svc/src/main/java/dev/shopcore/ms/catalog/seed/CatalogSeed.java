package dev.shopcore.ms.catalog.seed;

import dev.shopcore.ms.catalog.domain.CatalogRepositories;
import dev.shopcore.ms.catalog.domain.Category;
import dev.shopcore.ms.catalog.domain.Product;
import java.util.ArrayList;
import java.util.List;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** This context's slice of the shared test population (same ids and values as the monolith seed). */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class CatalogSeed implements ApplicationRunner {
    static final String[][] CATEGORIES = {
            {"Outdoor", "STANDARD"}, {"Footwear", "STANDARD"}, {"Kitchen", "STANDARD"}, {"Books", "EXEMPT"},
            {"Grocery", "REDUCED"}, {"Toys", "STANDARD"}, {"Electronics", "STANDARD"}, {"Garden", "STANDARD"},
            {"Health", "REDUCED"}, {"Office", "STANDARD"}, {"Pets", "STANDARD"}, {"Baby", "REDUCED"}};
    static final int PRODUCTS = 300;

    private final CatalogRepositories.Categories categories;
    private final CatalogRepositories.Products products;

    CatalogSeed(CatalogRepositories.Categories categories, CatalogRepositories.Products products) {
        this.categories = categories;
        this.products = products;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (products.count() > 0) {
            return;
        }
        List<Category> cats = new ArrayList<>();
        for (String[] c : CATEGORIES) {
            cats.add(categories.save(new Category(c[0], Category.TaxClass.valueOf(c[1]))));
        }
        String[] sizes = {"S", "M", "L"};
        String[] colours = {"black", "blue", "red", "green", "grey"};
        List<Product> ps = new ArrayList<>();
        for (int i = 1; i <= PRODUCTS; i++) {
            Category cat = cats.get((i - 1) % cats.size());
            Product p = new Product(cat.getName() + " item " + i, "Seeded product " + i, "Brand" + (i % 17), cat);
            for (int v = 0; v < 3; v++) {
                int n = (i - 1) * 3 + v + 1;
                p.addVariant(String.format("SKU-%05d", n), sizes[v], colours[(i + v) % colours.length], 200 + (n * 53) % 2800);
            }
            ps.add(p);
        }
        products.saveAll(ps);
    }
}
