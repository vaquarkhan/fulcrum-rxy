# platform-common

DM platform-common: every entity, repository and DTO, shared by all 13 services

- **Module:** `02-distributed-monolith/platform-common`
- **Library** (not deployed on its own)
- **Code size:** 1567 lines of Java (no blanks, comments, imports)

## Shared-library types it uses (6)

`cart.Cart`, `common.ApiExceptionHandler`, `common.Errors`, `fulfilment.FulfilmentModel`, `ordering.Order`, `payment.Payment`

## Packages

- `dev.shopcore.platform.cart`
- `dev.shopcore.platform.catalog`
- `dev.shopcore.platform.common`
- `dev.shopcore.platform.customer`
- `dev.shopcore.platform.fulfilment`
- `dev.shopcore.platform.inventory`
- `dev.shopcore.platform.ordering`
- `dev.shopcore.platform.payment`
- `dev.shopcore.platform.pricing`
- `dev.shopcore.platform.shared`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar platform-common/target/platform-common.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
