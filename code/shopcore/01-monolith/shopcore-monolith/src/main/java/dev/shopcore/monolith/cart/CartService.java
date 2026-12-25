package dev.shopcore.monolith.cart;

import dev.shopcore.monolith.catalog.CatalogService;
import dev.shopcore.monolith.common.Errors;
import dev.shopcore.monolith.customer.CustomerService;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CartService {

    public interface Carts extends JpaRepository<Cart, Long> {
    }

    private final Carts carts;
    private final CustomerService customers;
    private final CatalogService catalog;

    CartService(Carts carts, CustomerService customers, CatalogService catalog) {
        this.carts = carts;
        this.customers = customers;
        this.catalog = catalog;
    }

    @Transactional
    public Cart open(long customerId) {
        customers.get(customerId);
        return carts.save(new Cart(customerId));
    }

    @Transactional(readOnly = true)
    public Cart get(long cartId) {
        Cart c = carts.findById(cartId).orElseThrow(() -> new Errors.NotFound("cart", cartId));
        c.getLines().size();
        return c;
    }

    @Transactional
    public Cart addLine(long cartId, long variantId, int qty) {
        catalog.variant(variantId);       // must exist and be sellable
        Cart c = get(cartId);
        c.add(variantId, qty);
        return c;
    }

    @Transactional
    public Cart changeQty(long cartId, long lineId, int qty) {
        Cart c = get(cartId);
        c.changeQty(lineId, qty);
        return c;
    }

    @Transactional
    public Cart removeLine(long cartId, long lineId) {
        Cart c = get(cartId);
        c.remove(lineId);
        return c;
    }

    /** Loads an open, non-empty cart for checkout. */
    @Transactional(readOnly = true)
    public Cart forCheckout(long cartId) {
        Cart c = get(cartId);
        c.requireOpen();
        if (c.getLines().isEmpty()) {
            throw new Errors.BusinessRule("empty-cart", "cart is empty");
        }
        return c;
    }

    @Transactional
    public void close(long cartId) {
        get(cartId).markCheckedOut();
    }

    public static List<Long> variantIds(Cart c) {
        return c.getLines().stream().map(Cart.Line::getVariantId).toList();
    }
}
