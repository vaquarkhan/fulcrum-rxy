# ms-pricing

MS ms-pricing: Pricing: price list, promotions, coupons, tax

- **Module:** `03-microservices/pricing-svc`
- **Port:** `9203` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 448 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`GET /prices/{variantId}`, `POST /pricing/quote`

## Events it consumes

`OrderCancelled`, `OrderPlaced`

## Packages

- `dev.shopcore.ms.pricing`
- `dev.shopcore.ms.pricing.api`
- `dev.shopcore.ms.pricing.app`
- `dev.shopcore.ms.pricing.domain`
- `dev.shopcore.ms.pricing.events`
- `dev.shopcore.ms.pricing.seed`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar pricing-svc/target/ms-pricing.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
