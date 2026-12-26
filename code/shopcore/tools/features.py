"""ShopCore feature backlog: seven product changes, each written the way that build forces it.

These edits are applied AFTER the one-time split (tools/extract_*.py), exactly as a team would
work after a migration: the monolith changes its packages, the distributed monolith changes
whichever services and shared-library files the change reaches, and the microservices change the
context that owns the data (and, honestly, a second service when the change crosses a boundary).

  python tools/features.py --list
  python tools/features.py F01-gift-message        # apply one feature (fails cleanly if text not found)
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = "src/main/java/dev/shopcore"
MONO = f"01-monolith/shopcore-monolith/{J}/monolith"
PLAT = f"02-distributed-monolith/platform-common/{J}/platform"
DM = "02-distributed-monolith"
MS = "03-microservices"


def dm(svc, pkg, cls):
    return f"{DM}/{svc}/{J}/dm/{pkg}/{cls}.java"


def ms(svc, pkg, sub, cls):
    return f"{MS}/{svc}/{J}/ms/{pkg}/{sub}/{cls}.java"


CHECKOUT_BODY_OLD = ('                        @NotBlank @Pattern(regexp = "tok_[A-Za-z0-9_]{4,60}") String cardToken) {')
CHECKOUT_BODY_NEW = ('                        @NotBlank @Pattern(regexp = "tok_[A-Za-z0-9_]{4,60}") String cardToken,\n'
                     '                        @Size(max = 140) String giftMessage) {')
ORDER_FIELD_OLD = "    @Column(length = 20)\n    private String couponCode;\n"
ORDER_FIELD_NEW = ("    @Column(length = 20)\n    private String couponCode;\n\n"
                   "    /** F01: printed on the packing slip. */\n    @Column(length = 140)\n    private String giftMessage;\n")
ORDER_METHOD_OLD = "    public Long getId() {\n        return id;\n    }\n\n    public String getOrderRef() {"
ORDER_METHOD_NEW = ("    public void setGiftMessage(String message) {\n"
                    "        this.giftMessage = message == null || message.isBlank() ? null : message.strip();\n    }\n\n"
                    "    public String getGiftMessage() {\n        return giftMessage;\n    }\n\n"
                    "    public Long getId() {\n        return id;\n    }\n\n    public String getOrderRef() {")

TAX_FIELD_OLD = "        private int ratePermille;\n\n        protected TaxRule() {"
TAX_FIELD_NEW = ("        private int ratePermille;\n"
                 "        /** F02: a tax holiday; the rate is 0 between these instants. */\n"
                 "        private Instant holidayFrom;\n        private Instant holidayTo;\n\n        protected TaxRule() {")
TAX_METHOD_OLD = "        public String getRegion() {\n            return region;\n        }"
TAX_METHOD_NEW = ("        public int rateAt(Instant now) {\n"
                  "            boolean holiday = holidayFrom != null && holidayTo != null && !now.isBefore(holidayFrom) && now.isBefore(holidayTo);\n"
                  "            return holiday ? 0 : ratePermille;\n        }\n\n"
                  "        public void scheduleHoliday(Instant from, Instant to) {\n            holidayFrom = from;\n            holidayTo = to;\n        }\n\n"
                  "        public String getRegion() {\n            return region;\n        }")
TAX_USE_OLD = ".collect(Collectors.toMap(PricingModel.TaxRule::getTaxClass, PricingModel.TaxRule::getRatePermille));"
TAX_USE_NEW = ".collect(Collectors.toMap(PricingModel.TaxRule::getTaxClass, r -> r.rateAt(now)));"

FUEL_FIELD_OLD = "        private int baseDays;\n\n        protected Carrier() {"
FUEL_FIELD_NEW = "        private int baseDays;\n        /** F03: fuel surcharge on every shipment, in percent. */\n        private int fuelSurchargePercent = 7;\n\n        protected Carrier() {"
FUEL_PRICE_OLD = ("            long cents = baseCents + perKgCents * kg;\n"
                  "            return zone == 1 ? cents : cents * zone2Permille / 1000;")
FUEL_PRICE_NEW = ("            long cents = baseCents + perKgCents * kg;\n"
                  "            long zoned = zone == 1 ? cents : cents * zone2Permille / 1000;\n"
                  "            return zoned * (100 + fuelSurchargePercent) / 100;")
FUEL_GETTER_OLD = "        public long getBaseCents() {"
FUEL_GETTER_NEW = "        public int getFuelSurchargePercent() {\n            return fuelSurchargePercent;\n        }\n\n        public long getBaseCents() {"

HOLD_OLD = "    static final Duration HOLD = Duration.ofMinutes(15);\n"
HOLD_NEW = ("    static final Duration HOLD = Duration.ofMinutes(15);\n"
            "    /** F06: regions served by slower carriers keep the hold longer. */\n"
            "    static final Duration SLOW_REGION_HOLD = Duration.ofMinutes(30);\n\n"
            "    static Duration holdFor(String region) {\n"
            "        return \"IL\".equals(region) || \"WA\".equals(region) ? SLOW_REGION_HOLD : HOLD;\n    }\n")

FEATURES: dict[str, dict] = {
    "F01-gift-message": {
        "story": "A shopper can add a gift message (up to 140 characters) printed on the packing slip.",
        "edits": [
            (f"{MONO}/checkout/CheckoutController.java", CHECKOUT_BODY_OLD, CHECKOUT_BODY_NEW),
            (f"{MONO}/checkout/CheckoutController.java", "body.cardToken()));", "body.cardToken(), body.giftMessage()));"),
            (f"{MONO}/checkout/CheckoutService.java",
             "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken) {",
             "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {"),
            (f"{MONO}/checkout/CheckoutService.java", "        order.moveTo(Order.Status.PAID);\n        orders.save(order);",
             "        order.setGiftMessage(req.giftMessage());\n        order.moveTo(Order.Status.PAID);\n        orders.save(order);"),
            (f"{MONO}/ordering/Order.java", ORDER_FIELD_OLD, ORDER_FIELD_NEW),
            (f"{MONO}/ordering/Order.java", ORDER_METHOD_OLD, ORDER_METHOD_NEW),
            # distributed monolith: entry service, shared DTOs, shared entity, order service
            (dm("checkout-svc", "checkout", "CheckoutApplication"), CHECKOUT_BODY_OLD, CHECKOUT_BODY_NEW),
            (dm("checkout-svc", "checkout", "CheckoutApplication"), "body.cardToken()));", "body.cardToken(), body.giftMessage()));"),
            (f"{PLAT}/shared/Dtos.java", "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken) {",
             "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {"),
            (f"{PLAT}/shared/Dtos.java", "                                     List<OrderLineData> lines) {",
             "                                     List<OrderLineData> lines, String giftMessage) {"),
            (f"{PLAT}/ordering/Order.java", ORDER_FIELD_OLD, ORDER_FIELD_NEW),
            (f"{PLAT}/ordering/Order.java", ORDER_METHOD_OLD, ORDER_METHOD_NEW),
            (dm("checkout-svc", "checkout", "CheckoutService"), "cartDiscount.couponCode(), lines), Dtos.OrderCreated.class);",
             "cartDiscount.couponCode(), lines, req.giftMessage()), Dtos.OrderCreated.class);"),
            (dm("order-svc", "order", "OrderApplication"), "        o.moveTo(Order.Status.PAID);\n        orders.save(o);",
             "        o.setGiftMessage(req.giftMessage());\n        o.moveTo(Order.Status.PAID);\n        orders.save(o);"),
            # microservices: ordering only
            (ms("ordering-svc", "ordering", "api", "OrderingController"), CHECKOUT_BODY_OLD, CHECKOUT_BODY_NEW),
            (ms("ordering-svc", "ordering", "api", "OrderingController"), "body.cardToken()));", "body.cardToken(), body.giftMessage()));"),
            (ms("ordering-svc", "ordering", "app", "CheckoutService"),
             "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken) {",
             "public record CheckoutRequest(long cartId, Long addressId, String couponCode, String cardToken, String giftMessage) {"),
            (ms("ordering-svc", "ordering", "app", "CheckoutService"), "            o.moveTo(Order.Status.PAID);\n            orders.save(o);",
             "            o.setGiftMessage(req.giftMessage());\n            o.moveTo(Order.Status.PAID);\n            orders.save(o);"),
            (ms("ordering-svc", "ordering", "domain", "Order"), ORDER_FIELD_OLD, ORDER_FIELD_NEW),
            (ms("ordering-svc", "ordering", "domain", "Order"), ORDER_METHOD_OLD, ORDER_METHOD_NEW),
        ],
    },
    "F02-tax-holiday": {
        "story": "A region can run a sales-tax holiday: the rate is 0 between two dates.",
        "edits": [
            (f"{MONO}/pricing/PricingModel.java", TAX_FIELD_OLD, TAX_FIELD_NEW),
            (f"{MONO}/pricing/PricingModel.java", TAX_METHOD_OLD, TAX_METHOD_NEW),
            (f"{MONO}/pricing/PricingService.java", TAX_USE_OLD, TAX_USE_NEW),
            (f"{PLAT}/pricing/PricingModel.java", TAX_FIELD_OLD, TAX_FIELD_NEW),
            (f"{PLAT}/pricing/PricingModel.java", TAX_METHOD_OLD, TAX_METHOD_NEW),
            (dm("tax-svc", "tax", "TaxApplication"), ".mapToInt(PricingModel.TaxRule::getRatePermille)",
             ".mapToInt(r -> r.rateAt(java.time.Instant.now()))"),
            (ms("pricing-svc", "pricing", "domain", "PricingModel"), TAX_FIELD_OLD, TAX_FIELD_NEW),
            (ms("pricing-svc", "pricing", "domain", "PricingModel"), TAX_METHOD_OLD, TAX_METHOD_NEW),
            (ms("pricing-svc", "pricing", "app", "PricingService"), TAX_USE_OLD, TAX_USE_NEW),
        ],
    },
    "F03-fuel-surcharge": {
        "story": "Carriers add a fuel surcharge (7%) to every shipment price.",
        "edits": [
            (f"{MONO}/fulfilment/FulfilmentModel.java", FUEL_FIELD_OLD, FUEL_FIELD_NEW),
            (f"{MONO}/fulfilment/FulfilmentModel.java", FUEL_PRICE_OLD, FUEL_PRICE_NEW),
            (f"{MONO}/fulfilment/FulfilmentModel.java", FUEL_GETTER_OLD, FUEL_GETTER_NEW),
            (f"{PLAT}/fulfilment/FulfilmentModel.java", FUEL_FIELD_OLD, FUEL_FIELD_NEW),
            (f"{PLAT}/fulfilment/FulfilmentModel.java", FUEL_PRICE_OLD, FUEL_PRICE_NEW),
            (f"{PLAT}/fulfilment/FulfilmentModel.java", FUEL_GETTER_OLD, FUEL_GETTER_NEW),
            # microservices: the owner, plus ordering's rate-card copy (a real second touch)
            (ms("fulfilment-svc", "fulfilment", "domain", "FulfilmentModel"), FUEL_FIELD_OLD, FUEL_FIELD_NEW),
            (ms("fulfilment-svc", "fulfilment", "domain", "FulfilmentModel"), FUEL_PRICE_OLD, FUEL_PRICE_NEW),
            (ms("fulfilment-svc", "fulfilment", "domain", "FulfilmentModel"), FUEL_GETTER_OLD, FUEL_GETTER_NEW),
            (ms("fulfilment-svc", "fulfilment", "app", "FulfilmentService"),
             "public record RateCardEntry(String code, String name, long baseCents, long perKgCents, int zone2Permille, int baseDays) {",
             "public record RateCardEntry(String code, String name, long baseCents, long perKgCents, int zone2Permille, int baseDays,\n"
             "                                int fuelSurchargePercent) {"),
            (ms("fulfilment-svc", "fulfilment", "app", "FulfilmentService"),
             "c.getZone2Permille(), c.getBaseDays());", "c.getZone2Permille(), c.getBaseDays(), c.getFuelSurchargePercent());"),
            (ms("ordering-svc", "ordering", "domain", "Replicas"),
             "        private int baseDays;\n\n        protected CarrierReplica() {",
             "        private int baseDays;\n        private int fuelSurchargePercent;\n\n        protected CarrierReplica() {"),
            (ms("ordering-svc", "ordering", "domain", "Replicas"),
             "public CarrierReplica(String code, long baseCents, long perKgCents, int zone2Permille, int baseDays) {",
             "public CarrierReplica(String code, long baseCents, long perKgCents, int zone2Permille, int baseDays,\n"
             "                              int fuelSurchargePercent) {\n            this.fuelSurchargePercent = fuelSurchargePercent;"),
            (ms("ordering-svc", "ordering", "domain", "Replicas"), FUEL_PRICE_OLD, FUEL_PRICE_NEW),
            (ms("ordering-svc", "ordering", "app", "ReplicaService"),
             'c.path("zone2Permille").asInt(), c.path("baseDays").asInt()));',
             'c.path("zone2Permille").asInt(), c.path("baseDays").asInt(),\n'
             '                    c.path("fuelSurchargePercent").asInt()));'),
        ],
    },
    "F04-gold-free-shipping": {
        "story": "GOLD-tier customers get free shipping.",
        "edits": [
            (f"{MONO}/checkout/CheckoutService.java", "        long total = quote.totalCents() + shipping.cents();",
             "        long shippingCents = customer.getTier() == Customer.Tier.GOLD ? 0 : shipping.cents();   // F04\n"
             "        long total = quote.totalCents() + shippingCents;"),
            (f"{MONO}/checkout/CheckoutService.java", "quote.taxCents(), shipping.cents(), quote.couponCode());",
             "quote.taxCents(), shippingCents, quote.couponCode());"),
            (dm("checkout-svc", "checkout", "CheckoutService"), "        long total = subtotal - discount + tax + shipping.cents();",
             "        long shippingCents = \"GOLD\".equals(customer.tier()) ? 0 : shipping.cents();   // F04\n"
             "        long total = subtotal - discount + tax + shippingCents;"),
            (dm("checkout-svc", "checkout", "CheckoutService"), "discount, tax, shipping.cents(), cartDiscount.couponCode()",
             "discount, tax, shippingCents, cartDiscount.couponCode()"),
            (dm("checkout-svc", "checkout", "CheckoutService"), '"ALLOCATED", subtotal, discount, tax, shipping.cents(),',
             '"ALLOCATED", subtotal, discount, tax, shippingCents,'),
            (ms("ordering-svc", "ordering", "domain", "Replicas"), "        public int getLoyaltyPercent() {",
             "        public String getTier() {\n            return tier;\n        }\n\n        public int getLoyaltyPercent() {"),
            (ms("ordering-svc", "ordering", "app", "CheckoutService"),
             '        long total = quote.path("totalCents").asLong() + shippingCents;',
             '        if ("GOLD".equals(customer.getTier())) {\n            shippingCents = 0;   // F04\n        }\n'
             '        long total = quote.path("totalCents").asLong() + shippingCents;'),
        ],
    },
    "F05-high-value-review": {
        "story": "Payments over $1,500 from STANDARD-tier customers are held for manual fraud review.",
        "edits": [
            (f"{MONO}/payment/PaymentService.java", "import dev.shopcore.monolith.common.Errors;",
             "import dev.shopcore.monolith.common.Errors;\nimport dev.shopcore.monolith.customer.Customer;\n"
             "import dev.shopcore.monolith.customer.CustomerService;"),
            (f"{MONO}/payment/PaymentService.java",
             "    private final DeclineLog declineLog;\n\n    PaymentService(Payments payments, DeclineLog declineLog) {\n"
             "        this.payments = payments;\n        this.declineLog = declineLog;\n    }",
             "    private final DeclineLog declineLog;\n    private final CustomerService customers;\n\n"
             "    PaymentService(Payments payments, DeclineLog declineLog, CustomerService customers) {\n"
             "        this.payments = payments;\n        this.declineLog = declineLog;\n        this.customers = customers;\n    }"),
            (f"{MONO}/payment/PaymentService.java", "        if (amountCents > MAX_SINGLE_PAYMENT_CENTS) {",
             "        if (amountCents > 150_000 && customers.get(customerId).getTier() == Customer.Tier.STANDARD) {\n"
             "            return \"manual-review\";   // F05\n        }\n        if (amountCents > MAX_SINGLE_PAYMENT_CENTS) {"),
            # DM: fraud-svc simply reads the customers table through the shared library
            (dm("fraud-svc", "fraud", "FraudApplication"), "import dev.shopcore.platform.shared.Dtos;",
             "import dev.shopcore.platform.customer.Customer;\nimport dev.shopcore.platform.customer.CustomerRepositories;\n"
             "import dev.shopcore.platform.shared.Dtos;"),
            (dm("fraud-svc", "fraud", "FraudApplication"),
             "    private final SharedRepositories.Payments payments;\n\n    FraudController(SharedRepositories.Payments payments) {\n"
             "        this.payments = payments;\n    }",
             "    private final SharedRepositories.Payments payments;\n    private final CustomerRepositories.Customers customers;\n\n"
             "    FraudController(SharedRepositories.Payments payments, CustomerRepositories.Customers customers) {\n"
             "        this.payments = payments;\n        this.customers = customers;\n    }"),
            (dm("fraud-svc", "fraud", "FraudApplication"), "        if (req.amountCents() > MAX_SINGLE_PAYMENT_CENTS) {",
             "        if (req.amountCents() > 150_000 && customers.findById(req.customerId())\n"
             "                .map(c -> c.getTier() == Customer.Tier.STANDARD).orElse(true)) {\n"
             "            return new Dtos.FraudVerdict(false, \"manual-review\");   // F05\n        }\n"
             "        if (req.amountCents() > MAX_SINGLE_PAYMENT_CENTS) {"),
            # MS: payment does not know the tier, so ordering must send it (two services change)
            (ms("payment-svc", "payment", "app", "PaymentService"),
             "public Authorization authorize(String orderRef, long customerId, long amountCents, String cardToken) {",
             "public Authorization authorize(String orderRef, long customerId, long amountCents, String cardToken, String customerTier) {"),
            (ms("payment-svc", "payment", "app", "PaymentService"), "String reason = fraudCheck(customerId, amountCents, cardToken);",
             "String reason = fraudCheck(customerId, amountCents, cardToken, customerTier);"),
            (ms("payment-svc", "payment", "app", "PaymentService"),
             "private String fraudCheck(long customerId, long amountCents, String cardToken) {",
             "private String fraudCheck(long customerId, long amountCents, String cardToken, String customerTier) {"),
            (ms("payment-svc", "payment", "app", "PaymentService"), "        if (amountCents > MAX_SINGLE_PAYMENT_CENTS) {",
             "        if (amountCents > 150_000 && \"STANDARD\".equals(customerTier)) {\n"
             "            return \"manual-review\";   // F05\n        }\n        if (amountCents > MAX_SINGLE_PAYMENT_CENTS) {"),
            (ms("payment-svc", "payment", "api", "PaymentController"), "                            @NotBlank String cardToken) {",
             "                            @NotBlank String cardToken, String customerTier) {"),
            (ms("payment-svc", "payment", "api", "PaymentController"),
             "return service.authorize(req.orderRef(), req.customerId(), req.amountCents(), req.cardToken());",
             "return service.authorize(req.orderRef(), req.customerId(), req.amountCents(), req.cardToken(), req.customerTier());"),
            (ms("ordering-svc", "ordering", "app", "CheckoutService"),
             "    record AuthorizeRequest(String orderRef, long customerId, long amountCents, String cardToken) {",
             "    record AuthorizeRequest(String orderRef, long customerId, long amountCents, String cardToken, String customerTier) {"),
            (ms("ordering-svc", "ordering", "app", "CheckoutService"),
             "new AuthorizeRequest(orderRef, customer.getCustomerId(), total, req.cardToken())",
             "new AuthorizeRequest(orderRef, customer.getCustomerId(), total, req.cardToken(), customer.getTier())"),
        ],
    },
    "F06-regional-hold-time": {
        "story": "Stock holds last 30 minutes in regions served by slower carriers (IL, WA), 15 elsewhere.",
        "edits": [
            (f"{MONO}/inventory/InventoryService.java", HOLD_OLD, HOLD_NEW),
            (f"{MONO}/inventory/InventoryService.java", "new InventoryModel.Reservation(orderRef, Instant.now().plus(HOLD));",
             "new InventoryModel.Reservation(orderRef, Instant.now().plus(holdFor(region)));"),
            (dm("inventory-svc", "inventory", "InventoryApplication"), HOLD_OLD, HOLD_NEW),
            (dm("inventory-svc", "inventory", "InventoryApplication"),
             "new InventoryModel.Reservation(req.orderRef(), Instant.now().plus(HOLD))",
             "new InventoryModel.Reservation(req.orderRef(), Instant.now().plus(holdFor(req.region())))"),
            (ms("inventory-svc", "inventory", "app", "InventoryService"), HOLD_OLD, HOLD_NEW),
            (ms("inventory-svc", "inventory", "app", "InventoryService"),
             "new InventoryModel.Reservation(orderRef, Instant.now().plus(HOLD));",
             "new InventoryModel.Reservation(orderRef, Instant.now().plus(holdFor(region)));"),
        ],
    },
    "F07-order-tracking": {
        "story": "Order details show the carrier tracking number once the order has shipped.",
        "edits": [
            (f"{MONO}/ordering/OrderController.java", "    private final OrderService service;\n\n    OrderController(OrderService service) {\n"
             "        this.service = service;\n    }",
             "    private final OrderService service;\n    private final dev.shopcore.monolith.fulfilment.FulfilmentService fulfilment;\n\n"
             "    OrderController(OrderService service, dev.shopcore.monolith.fulfilment.FulfilmentService fulfilment) {\n"
             "        this.service = service;\n        this.fulfilment = fulfilment;\n    }\n\n"
             "    /** F07: tracking numbers of the order's shipments. */\n"
             "    @GetMapping(\"/orders/{id}/tracking\")\n"
             "    List<String> tracking(@PathVariable long id) {\n"
             "        return fulfilment.forOrder(service.get(id).getOrderRef()).stream()\n"
             "                .map(dev.shopcore.monolith.fulfilment.FulfilmentModel.Shipment::getTrackingNo)\n"
             "                .filter(java.util.Objects::nonNull).toList();\n    }"),
            # DM: order-svc reads shipping-svc's table through the shared library
            (dm("order-svc", "order", "OrderApplication"), "    private final OrderService service;\n\n    OrderController(OrderService service) {\n"
             "        this.service = service;\n    }",
             "    private final OrderService service;\n    private final SharedRepositories.Shipments shipments;\n\n"
             "    OrderController(OrderService service, SharedRepositories.Shipments shipments) {\n"
             "        this.service = service;\n        this.shipments = shipments;\n    }\n\n"
             "    /** F07: tracking numbers, read straight from the shipments table. */\n"
             "    @GetMapping(\"/orders/{id}/tracking\")\n"
             "    java.util.List<String> tracking(@PathVariable long id) {\n"
             "        return shipments.findByOrderRefOrderById(service.get(id).getOrderRef()).stream()\n"
             "                .map(dev.shopcore.platform.fulfilment.FulfilmentModel.Shipment::getTrackingNo)\n"
             "                .filter(java.util.Objects::nonNull).toList();\n    }"),
            # MS: ordering keeps the tracking number from ShipmentShipped
            (ms("ordering-svc", "ordering", "domain", "Order"), "    @Column(length = 140)\n    private String giftMessage;\n",
             "    @Column(length = 140)\n    private String giftMessage;\n\n    /** F07: from ShipmentShipped. */\n"
             "    @Column(length = 24)\n    private String trackingNo;\n"),
            (ms("ordering-svc", "ordering", "domain", "Order"), "    public String getGiftMessage() {",
             "    public void setTrackingNo(String trackingNo) {\n        this.trackingNo = trackingNo;\n    }\n\n"
             "    public String getTrackingNo() {\n        return trackingNo;\n    }\n\n    public String getGiftMessage() {"),
            (ms("ordering-svc", "ordering", "app", "OrderService"), "    public void markShipped(String orderRef) {\n"
             "        orders.findByOrderRef(orderRef).ifPresent(o -> {",
             "    public void markShipped(String orderRef, String trackingNo) {\n"
             "        orders.findByOrderRef(orderRef).ifPresent(o -> {\n            o.setTrackingNo(trackingNo);"),
            (ms("ordering-svc", "ordering", "events", "OrderingEventHandlers"), 'orders.markShipped(p.path("orderRef").asText());',
             'orders.markShipped(p.path("orderRef").asText(), p.path("trackingNo").asText());'),
            (ms("ordering-svc", "ordering", "api", "OrderingController"), '    @PostMapping("/orders/{id}/cancel")',
             '    /** F07: the tracking number kept from ShipmentShipped. */\n'
             '    @GetMapping("/orders/{id}/tracking")\n'
             '    List<String> tracking(@PathVariable long id) {\n'
             '        String t = orders.get(id).getTrackingNo();\n'
             '        return t == null ? List.of() : List.of(t);\n    }\n\n'
             '    @PostMapping("/orders/{id}/cancel")'),
        ],
    },
}


def apply(name: str) -> int:
    pending: dict[str, str] = {}
    for rel, old, new in FEATURES[name]["edits"]:
        path = os.path.join(ROOT, rel)
        text = pending.get(rel)
        if text is None:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        n = text.count(old)
        if n != 1:
            print(f"FAIL {name}: expected 1 match in {rel}, found {n}:\n{old[:300]}")
            return 1
        pending[rel] = text.replace(old, new)
    for rel, text in pending.items():
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(f"applied {name}: {FEATURES[name]['story']} ({len(FEATURES[name]['edits'])} edits in {len(pending)} files)")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        for k, v in FEATURES.items():
            print(k, "-", v["story"])
        sys.exit(0)
    if len(sys.argv) != 2 or sys.argv[1] not in FEATURES:
        print(__doc__)
        sys.exit(2)
    sys.exit(apply(sys.argv[1]))
