# dm-promotion

DM dm-promotion: promotions and coupons tables

- **Module:** `02-distributed-monolith/promotion-svc`
- **Port:** `9104` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 78 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`POST /coupons/{code}/redeem`, `POST /coupons/{code}/release`, `POST /promotions/cart`, `POST /promotions/line`

## Shared-library types it uses (5)

`common.Errors`, `pricing.PricingModel`, `pricing.PricingRepositories`, `shared.Dtos`, `shared.PlatformConfig`

## Packages

- `dev.shopcore.dm.promotion`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar promotion-svc/target/dm-promotion.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
