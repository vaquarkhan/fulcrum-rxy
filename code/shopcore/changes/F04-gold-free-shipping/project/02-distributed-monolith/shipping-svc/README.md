# dm-shipping

DM dm-shipping: carriers and shipments tables

- **Module:** `02-distributed-monolith/shipping-svc`
- **Port:** `9112` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 111 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /shipments/{ref}`, `POST /shipments/allocate`, `POST /shipments/{ref}/cancel`, `POST /shipments/{ref}/ship`, `POST /shipping/quote`

## Synchronous calls it makes

`dm-inventory`, `dm-notification`, `dm-order`, `dm-payment`

## Shared-library types it uses (7)

`common.Errors`, `fulfilment.FulfilmentModel`, `ordering.Order`, `shared.Dtos`, `shared.PlatformConfig`, `shared.Remote`, `shared.SharedRepositories`

## Packages

- `dev.shopcore.dm.shipping`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar shipping-svc/target/dm-shipping.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
