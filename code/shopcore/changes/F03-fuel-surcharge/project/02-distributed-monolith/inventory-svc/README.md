# dm-inventory

DM dm-inventory: stock and reservation tables

- **Module:** `02-distributed-monolith/inventory-svc`
- **Port:** `9106` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 97 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /inventory/{variantId}`, `POST /reservations/lines`, `POST /reservations/{ref}/commit`, `POST /reservations/{ref}/release`

## Shared-library types it uses (5)

`common.Errors`, `inventory.InventoryModel`, `inventory.InventoryRepositories`, `shared.Dtos`, `shared.PlatformConfig`

## Packages

- `dev.shopcore.dm.inventory`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar inventory-svc/target/dm-inventory.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
