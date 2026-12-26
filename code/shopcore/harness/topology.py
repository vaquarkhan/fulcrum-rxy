"""Which processes make up each build, in start order, and where the shopper API lives."""

ARCHS = {
    "monolith": {
        "label": "Monolith",
        "cart": 9000, "checkout": 9000, "entry": "monolith",
        "services": [("monolith", "01-monolith/shopcore-monolith/target/shopcore-monolith.jar", 9000)],
        "infra": [],
    },
    "distributed-monolith": {
        "label": "Distributed monolith",
        "cart": 9107, "checkout": 9108, "entry": "dm-checkout",
        "services": [
            ("dm-database", "02-distributed-monolith/database/target/dm-database.jar", 9100),
            ("dm-customer", "02-distributed-monolith/customer-svc/target/dm-customer.jar", 9101),
            ("dm-catalog", "02-distributed-monolith/catalog-svc/target/dm-catalog.jar", 9102),
            ("dm-price", "02-distributed-monolith/price-svc/target/dm-price.jar", 9103),
            ("dm-promotion", "02-distributed-monolith/promotion-svc/target/dm-promotion.jar", 9104),
            ("dm-tax", "02-distributed-monolith/tax-svc/target/dm-tax.jar", 9105),
            ("dm-inventory", "02-distributed-monolith/inventory-svc/target/dm-inventory.jar", 9106),
            ("dm-cart", "02-distributed-monolith/cart-svc/target/dm-cart.jar", 9107),
            ("dm-order", "02-distributed-monolith/order-svc/target/dm-order.jar", 9109),
            ("dm-payment", "02-distributed-monolith/payment-svc/target/dm-payment.jar", 9110),
            ("dm-fraud", "02-distributed-monolith/fraud-svc/target/dm-fraud.jar", 9111),
            ("dm-shipping", "02-distributed-monolith/shipping-svc/target/dm-shipping.jar", 9112),
            ("dm-notification", "02-distributed-monolith/notification-svc/target/dm-notification.jar", 9113),
            ("dm-checkout", "02-distributed-monolith/checkout-svc/target/dm-checkout.jar", 9108),
        ],
        # the shared database is infrastructure, not a boundary; it is still drilled (it is a single point of failure)
        "infra": ["dm-database"],
    },
    "microservices": {
        "label": "Microservices",
        "cart": 9205, "checkout": 9205, "entry": "ms-ordering",
        "services": [
            ("ms-customer", "03-microservices/customer-svc/target/ms-customer.jar", 9201),
            ("ms-catalog", "03-microservices/catalog-svc/target/ms-catalog.jar", 9202),
            ("ms-pricing", "03-microservices/pricing-svc/target/ms-pricing.jar", 9203),
            ("ms-inventory", "03-microservices/inventory-svc/target/ms-inventory.jar", 9204),
            ("ms-payment", "03-microservices/payment-svc/target/ms-payment.jar", 9206),
            ("ms-fulfilment", "03-microservices/fulfilment-svc/target/ms-fulfilment.jar", 9207),
            ("ms-notification", "03-microservices/notification-svc/target/ms-notification.jar", 9208),
            ("ms-ordering", "03-microservices/ordering-svc/target/ms-ordering.jar", 9205),
        ],
        "infra": [],
    },
}
