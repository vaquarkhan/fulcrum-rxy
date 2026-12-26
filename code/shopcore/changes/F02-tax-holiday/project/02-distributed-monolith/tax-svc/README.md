# dm-tax

DM dm-tax: tax_rules table

- **Module:** `02-distributed-monolith/tax-svc`
- **Port:** `9105` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 22 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /tax/{region}/{taxClass}`

## Shared-library types it uses (4)

`pricing.PricingModel`, `pricing.PricingRepositories`, `shared.Dtos`, `shared.PlatformConfig`

## Packages

- `dev.shopcore.dm.tax`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar tax-svc/target/dm-tax.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
