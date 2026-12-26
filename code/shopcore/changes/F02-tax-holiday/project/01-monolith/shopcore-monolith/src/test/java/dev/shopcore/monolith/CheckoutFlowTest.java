package dev.shopcore.monolith;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class CheckoutFlowTest {

    @Autowired
    TestRestTemplate http;

    @SuppressWarnings("unchecked")
    private Map<String, Object> post(String path, Object body, HttpStatus expected) {
        ResponseEntity<Map> r = http.postForEntity(path, body, Map.class);
        assertThat(r.getStatusCode()).as(path + " -> " + r.getBody()).isEqualTo(expected);
        return r.getBody();
    }

    private long cartWith(long customerId, long... variantIds) {
        long cartId = ((Number) post("/carts", Map.of("customerId", customerId), HttpStatus.CREATED).get("id")).longValue();
        for (long v : variantIds) {
            post("/carts/" + cartId + "/lines", Map.of("variantId", v, "qty", 2), HttpStatus.OK);
        }
        return cartId;
    }

    private long available(long variantId) {
        List<Map<String, Object>> rows = http.exchange("/inventory/" + variantId, HttpMethod.GET, null,
                new ParameterizedTypeReference<List<Map<String, Object>>>() { }).getBody();
        return rows.stream().mapToLong(r -> ((Number) r.get("available")).longValue()).sum();
    }

    @Test
    void checkoutShipAndCancelFollowTheOrderLifecycle() {
        long cart = cartWith(10, 31, 32, 16);   // customer 10 is GOLD; variant 16 (product 6) is in the Toys 2+1 category
        Map<String, Object> placed = post("/checkout", Map.of("cartId", cart, "cardToken", "tok_visa_4242"), HttpStatus.CREATED);
        assertThat(placed.get("status")).isEqualTo("ALLOCATED");
        assertThat(((Number) placed.get("totalCents")).longValue()).isPositive();
        assertThat((List<String>) placed.get("applied")).contains("loyalty 5%");
        String ref = (String) placed.get("orderRef");

        List<Map<String, Object>> shipped = http.exchange("/shipments/" + ref + "/ship", HttpMethod.POST, null,
                new ParameterizedTypeReference<List<Map<String, Object>>>() { }).getBody();
        assertThat(shipped).allSatisfy(s -> assertThat(s.get("status")).isEqualTo("SHIPPED"));
        long orderId = ((Number) placed.get("orderId")).longValue();
        assertThat(http.getForObject("/orders/" + orderId, Map.class).get("status")).isEqualTo("SHIPPED");
        assertThat(http.getForObject("/payments/" + ref, Map.class).get("status")).isEqualTo("CAPTURED");
        // shipped orders cannot be cancelled
        assertThat(http.postForEntity("/orders/" + orderId + "/cancel", null, Map.class).getStatusCode()).isEqualTo(HttpStatus.CONFLICT);
    }

    @Test
    void declinedCardRollsBackTheStockHold() {
        long before = available(200);
        long cart = cartWith(7, 200);
        Map<String, Object> err = post("/checkout", Map.of("cartId", cart, "cardToken", "tok_decline_0001"),
                HttpStatus.UNPROCESSABLE_ENTITY);
        assertThat(err.get("title")).isEqualTo("payment-declined");
        assertThat(available(200)).isEqualTo(before);
        // the cart is still open, so the customer can retry with another card
        post("/checkout", Map.of("cartId", cart, "cardToken", "tok_visa_4242"), HttpStatus.CREATED);
        assertThat(available(200)).isEqualTo(before - 2);
    }

    @Test
    void couponAndCancellationReleaseStockAndRefund() {
        long before = available(401);
        long cart = cartWith(3, 401, 402);
        Map<String, Object> placed = post("/checkout", Map.of("cartId", cart, "couponCode", "SAVE10", "cardToken", "tok_visa_4242"),
                HttpStatus.CREATED);
        assertThat((List<String>) placed.get("applied")).contains("coupon SAVE10");
        long orderId = ((Number) placed.get("orderId")).longValue();
        Map<String, Object> cancelled = post("/orders/" + orderId + "/cancel", null, HttpStatus.OK);
        assertThat(cancelled.get("status")).isEqualTo("CANCELLED");
        assertThat(available(401)).isEqualTo(before);
        assertThat(http.getForObject("/payments/" + placed.get("orderRef"), Map.class).get("status")).isEqualTo("VOIDED");
    }

    @Test
    void invalidRequestsAreRejectedWithProblemDetails() {
        long cart = cartWith(4, 5);
        assertThat(post("/checkout", Map.of("cartId", cart, "cardToken", "visa"), HttpStatus.BAD_REQUEST).get("title"))
                .isEqualTo("invalid-request");
        assertThat(post("/checkout", Map.of("cartId", cart, "couponCode", "NOPE", "cardToken", "tok_visa_4242"),
                HttpStatus.UNPROCESSABLE_ENTITY).get("title")).isEqualTo("coupon-invalid");
        assertThat(post("/carts/" + cart + "/lines", Map.of("variantId", 999_999, "qty", 1), HttpStatus.NOT_FOUND).get("title"))
                .isEqualTo("not-found");
    }
}
