package dev.shopcore.monolith.seed;

import dev.shopcore.monolith.catalog.CatalogRepositories;
import dev.shopcore.monolith.catalog.Category;
import dev.shopcore.monolith.catalog.Product;
import dev.shopcore.monolith.customer.Address;
import dev.shopcore.monolith.customer.Customer;
import dev.shopcore.monolith.customer.CustomerRepositories;
import dev.shopcore.monolith.fulfilment.FulfilmentModel;
import dev.shopcore.monolith.fulfilment.FulfilmentService;
import dev.shopcore.monolith.inventory.InventoryModel;
import dev.shopcore.monolith.inventory.InventoryRepositories;
import dev.shopcore.monolith.pricing.PricingModel;
import dev.shopcore.monolith.pricing.PricingRepositories;
import java.util.ArrayList;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * Deterministic test population, identical in every build so the same load test can drive all
 * three: 1,000 customers, 12 categories, 300 products x 3 variants, 3 warehouses, 5 tax regions,
 * 3 carriers, 3 promotions, 2 coupons. Ids are assigned in insertion order starting at 1.
 */
@Component
@ConditionalOnProperty(name = "shopcore.seed.enabled", havingValue = "true")
class DemoData implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(DemoData.class);

    static final String[] REGIONS = {"CA", "NY", "TX", "WA", "IL"};
    static final String[][] CATEGORIES = {
            {"Outdoor", "STANDARD"}, {"Footwear", "STANDARD"}, {"Kitchen", "STANDARD"}, {"Books", "EXEMPT"},
            {"Grocery", "REDUCED"}, {"Toys", "STANDARD"}, {"Electronics", "STANDARD"}, {"Garden", "STANDARD"},
            {"Health", "REDUCED"}, {"Office", "STANDARD"}, {"Pets", "STANDARD"}, {"Baby", "REDUCED"}};
    static final int PRODUCTS = 300;
    static final int CUSTOMERS = 1000;

    private final CustomerRepositories.Customers customers;
    private final CustomerRepositories.Addresses addresses;
    private final CatalogRepositories.Categories categories;
    private final CatalogRepositories.Products products;
    private final PricingRepositories.Prices prices;
    private final PricingRepositories.Promotions promotions;
    private final PricingRepositories.Coupons coupons;
    private final PricingRepositories.TaxRules taxRules;
    private final InventoryRepositories.Warehouses warehouses;
    private final InventoryRepositories.StockItems stock;
    private final FulfilmentService.Carriers carriers;

    DemoData(CustomerRepositories.Customers customers, CustomerRepositories.Addresses addresses,
             CatalogRepositories.Categories categories, CatalogRepositories.Products products,
             PricingRepositories.Prices prices, PricingRepositories.Promotions promotions,
             PricingRepositories.Coupons coupons, PricingRepositories.TaxRules taxRules,
             InventoryRepositories.Warehouses warehouses, InventoryRepositories.StockItems stock,
             FulfilmentService.Carriers carriers) {
        this.customers = customers;
        this.addresses = addresses;
        this.categories = categories;
        this.products = products;
        this.prices = prices;
        this.promotions = promotions;
        this.coupons = coupons;
        this.taxRules = taxRules;
        this.warehouses = warehouses;
        this.stock = stock;
        this.carriers = carriers;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (customers.count() > 0) {
            return;
        }
        // catalog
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

        // pricing
        List<PricingModel.PriceEntry> priceList = new ArrayList<>();
        for (int n = 1; n <= PRODUCTS * 3; n++) {
            priceList.add(new PricingModel.PriceEntry(n, 499 + (n * 37L) % 9500));
        }
        prices.saveAll(priceList);
        promotions.save(PricingModel.Promotion.categoryPercent("Kitchen week 10%", cats.get(2).getId(), 10));
        promotions.save(PricingModel.Promotion.buyXGetY("Toys 2+1", cats.get(5).getId(), 2, 1));
        promotions.save(PricingModel.Promotion.cartThreshold("$10 off $100", 10_000, 1_000));
        coupons.save(new PricingModel.Coupon("SAVE10", 10, 10_000_000, null));
        coupons.save(new PricingModel.Coupon("WELCOME5", 5, 10_000_000, null));
        int[][] rates = {{82, 41, 0}, {88, 40, 0}, {62, 30, 0}, {65, 30, 0}, {63, 10, 0}};
        for (int r = 0; r < REGIONS.length; r++) {
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "STANDARD", rates[r][0]));
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "REDUCED", rates[r][1]));
            taxRules.save(new PricingModel.TaxRule(REGIONS[r], "EXEMPT", rates[r][2]));
        }

        // inventory: every variant in every warehouse, except every 7th variant is not stocked in the east
        List<InventoryModel.Warehouse> whs = warehouses.saveAll(List.of(
                new InventoryModel.Warehouse("W-WEST", "CA"), new InventoryModel.Warehouse("W-EAST", "NY"),
                new InventoryModel.Warehouse("W-CENT", "TX")));
        List<InventoryModel.StockItem> items = new ArrayList<>();
        for (int n = 1; n <= PRODUCTS * 3; n++) {
            for (InventoryModel.Warehouse w : whs) {
                if (n % 7 == 0 && w.getCode().equals("W-EAST")) {
                    continue;
                }
                items.add(new InventoryModel.StockItem(w, n, 1_000_000));
            }
        }
        stock.saveAll(items);

        // fulfilment
        carriers.saveAll(List.of(
                new FulfilmentModel.Carrier("UPS-G", "UPS Ground", 599, 120, 1400, 3),
                new FulfilmentModel.Carrier("FDX-E", "FedEx Express", 999, 150, 1250, 1),
                new FulfilmentModel.Carrier("USPS-P", "USPS Priority", 499, 180, 1600, 2)));

        // customers: 10% gold, 10% silver, one address each across the five regions
        for (int i = 1; i <= CUSTOMERS; i++) {
            Customer c = new Customer(String.format("customer%04d@example.test", i), "Customer " + i);
            c.seedLifetimePoints(i % 10 == 0 ? 6_000 : i % 10 == 5 ? 1_500 : 0);
            customers.save(c);
            addresses.save(new Address(c, i + " Main St", "City" + (i % 40), REGIONS[i % REGIONS.length],
                    String.format("%05d", 10_000 + i), true));
        }
        log.info("seeded {} customers, {} products, {} variants, {} stock rows", CUSTOMERS, PRODUCTS, PRODUCTS * 3, items.size());
    }
}
