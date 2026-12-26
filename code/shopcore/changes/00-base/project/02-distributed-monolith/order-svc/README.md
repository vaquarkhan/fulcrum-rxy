# dm-order

DM dm-order: orders and order_lines tables

- **Module:** `02-distributed-monolith/order-svc`
- **Port:** `9109` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 96 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /orders/{id}/tracking`, `GET /orders/{id}`, `POST /orders/{id}/cancel`, `POST /orders/{ref}/advance`, `POST /orders`

## Synchronous calls it makes

`dm-customer`, `dm-inventory`, `dm-notification`, `dm-payment`, `dm-promotion`, `dm-shipping`

## Shared-library types it uses (6)

`common.Errors`, `ordering.Order`, `shared.Dtos`, `shared.PlatformConfig`, `shared.Remote`, `shared.SharedRepositories`

## Packages

- `dev.shopcore.dm.order`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar order-svc/target/dm-order.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
