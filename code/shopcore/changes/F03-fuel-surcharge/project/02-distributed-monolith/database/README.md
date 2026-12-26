# dm-database

DM dm-database: hosts the ONE shared database (H2 over TCP) and loads the seed data

- **Module:** `02-distributed-monolith/database`
- **Port:** `9100` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 117 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## Shared-library types it uses (14)

`catalog.CatalogRepositories`, `catalog.Category`, `catalog.Product`, `customer.Address`, `customer.Customer`, `customer.CustomerRepositories`, `fulfilment.FulfilmentModel`, `inventory.InventoryModel`, `inventory.InventoryRepositories`, `pricing.PricingModel`, `pricing.PricingRepositories`, `shared.PlatformConfig`, `shared.SharedRepositories`, `shared.Topology`

## Packages

- `dev.shopcore.dm.database`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar database/target/dm-database.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
