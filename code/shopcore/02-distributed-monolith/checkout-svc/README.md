# dm-checkout

DM dm-checkout: entry point; orchestrates every other service synchronously

- **Module:** `02-distributed-monolith/checkout-svc`
- **Port:** `9108` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 168 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`POST /checkout`

## Synchronous calls it makes

`dm-cart`, `dm-catalog`, `dm-customer`, `dm-inventory`, `dm-notification`, `dm-order`, `dm-payment`, `dm-price`, `dm-promotion`, `dm-shipping`, `dm-tax`

## Shared-library types it uses (4)

`common.Errors`, `shared.Dtos`, `shared.PlatformConfig`, `shared.Remote`

## Packages

- `dev.shopcore.dm.checkout`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar checkout-svc/target/dm-checkout.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
