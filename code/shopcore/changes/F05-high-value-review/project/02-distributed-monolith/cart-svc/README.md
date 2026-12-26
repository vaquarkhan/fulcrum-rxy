# dm-cart

DM dm-cart: carts and cart_lines tables

- **Module:** `02-distributed-monolith/cart-svc`
- **Port:** `9107` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 50 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /carts/{id}`, `POST /carts/{id}/close`, `POST /carts/{id}/lines`, `POST /carts`

## Synchronous calls it makes

`dm-catalog`, `dm-customer`

## Shared-library types it uses (6)

`cart.Cart`, `common.Errors`, `shared.Dtos`, `shared.PlatformConfig`, `shared.Remote`, `shared.SharedRepositories`

## Packages

- `dev.shopcore.dm.cart`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar cart-svc/target/dm-cart.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
