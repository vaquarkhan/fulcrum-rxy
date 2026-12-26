package dev.shopcore.ms.ordering.app;

import dev.shopcore.messaging.Problems;
import dev.shopcore.ms.ordering.domain.Cart;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CartService {

    public interface Carts extends JpaRepository<Cart, Long> {
    }

    private final Carts carts;
    private final ReplicaService replicas;

    CartService(Carts carts, ReplicaService replicas) {
        this.carts = carts;
        this.replicas = replicas;
    }

    @Transactional
    public Cart open(long customerId) {
        replicas.customer(customerId);                         // local copy, no call
        return carts.save(new Cart(customerId));
    }

    @Transactional(readOnly = true)
    public Cart get(long cartId) {
        Cart c = carts.findById(cartId).orElseThrow(() -> Problems.Problem.notFound("cart", cartId));
        c.getLines().size();
        return c;
    }

    @Transactional
    public Cart addLine(long cartId, long variantId, int qty) {
        replicas.variants(List.of(variantId));                 // must exist and be sellable (local copy)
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

    @Transactional(readOnly = true)
    public Cart forCheckout(long cartId) {
        Cart c = get(cartId);
        c.requireOpen();
        if (c.getLines().isEmpty()) {
            throw Problems.Problem.rule("empty-cart", "cart is empty");
        }
        return c;
    }

    @Transactional
    public void close(long cartId) {
        get(cartId).markCheckedOut();
    }
}
