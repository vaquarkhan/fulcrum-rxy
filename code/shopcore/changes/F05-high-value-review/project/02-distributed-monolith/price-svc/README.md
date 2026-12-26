# dm-price

DM dm-price: price_entries table

- **Module:** `02-distributed-monolith/price-svc`
- **Port:** `9103` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 21 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /prices/{variantId}`

## Shared-library types it uses (4)

`common.Errors`, `pricing.PricingRepositories`, `shared.Dtos`, `shared.PlatformConfig`

## Packages

- `dev.shopcore.dm.price`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar price-svc/target/dm-price.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
