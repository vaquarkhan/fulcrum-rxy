package dev.shopcore.platform.shared;

import java.util.List;

/**
 * Every request and response passed between services, in one shared file. Any field change here
 * recompiles and redeploys all 13 services together.
 */
public final class Dtos {
    private Dtos() {
    }

    // customer
    public record CustomerInfo(long id, String email, String fullName, String tier, int loyaltyPercent) {
    }

    public record ShippingAddress(long id, String line1, String city, String region, String postalCode) {
    }

    public record PointsRequest(long amountCents, boolean reverse) {
    }

    // catalog
    public record VariantInfo(long variantId, String sku, long productId, String productName, long categoryId,
                              String taxClass, int weightGrams, boolean active) {
    }

    // price / promotion / tax
    public record PriceInfo(long variantId, long listPriceCents) {
    }

    public record LineDiscountRequest(long variantId, long categoryId, int qty, long unitCents) {
    }

    public record LineDiscount(long discountCents, List<String> applied) {
    }

    public record CartDiscountRequest(long afterLineDiscountsCents, int loyaltyPercent, String couponCode) {
    }

    public record CartDiscount(long discountCents, List<String> applied, String couponCode) {
    }

    public record TaxRate(String region, String taxClass, int ratePermille) {
    }

    // inventory
    public record ReserveLineRequest(String orderRef, String region, long variantId, int qty) {
    }

    public record ReservedLine(long variantId, int qty, long warehouseId, String warehouseRegion) {
    }

    // cart
    public record CartLineView(long id, long variantId, int qty) {
    }

    public record CartView(long id, long customerId, String status, List<CartLineView> lines) {
    }

    // shipping
    public record Parcel(String fromRegion, int weightGrams) {
    }

    public record ShippingQuoteRequest(String toRegion, List<Parcel> parcels) {
    }

    public record ShippingQuote(String carrierCode, long cents, int etaDays) {
    }

    public record AllocatedLine(long warehouseId, String warehouseRegion, int qty, int unitWeightGrams) {
    }

    public record AllocateRequest(String orderRef, String toRegion, String carrierCode, List<AllocatedLine> lines) {
    }

    // payment / fraud
    public record AuthorizeRequest(String orderRef, long customerId, long amountCents, String cardToken) {
    }

    public record Authorization(String orderRef, String status, String authCode, String declineReason) {
        public boolean approved() {
            return "AUTHORIZED".equals(status);
        }
    }

    public record FraudCheckRequest(long customerId, long amountCents, String cardToken) {
    }

    public record FraudVerdict(boolean allow, String reason) {
    }

    // order
    public record OrderLineData(long variantId, String sku, int qty, long unitCents, long discountCents, long taxCents) {
    }

    public record CreateOrderRequest(String orderRef, long customerId, ShippingAddress shipTo, long subtotalCents,
                                     long discountCents, long taxCents, long shippingCents, String couponCode,
                                     List<OrderLineData> lines, String giftMessage) {
    }

    public record OrderCreated(long orderId, String orderRef, String status, long totalCents) {
    }

    public record AdvanceRequest(String status) {
    }

    // notification
    public record NotifyRequest(long customerId, String template, java.util.Map<String, String> params) {
    }

    // checkout (entry point)
    public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {
    }

    public record CheckoutResult(long orderId, String orderRef, String status, long subtotalCents, long discountCents,
                                 long taxCents, long shippingCents, long totalCents, int etaDays, List<String> applied) {
    }
}
