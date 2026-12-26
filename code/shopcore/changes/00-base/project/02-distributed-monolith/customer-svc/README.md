# dm-customer

DM dm-customer: customers and addresses tables

- **Module:** `02-distributed-monolith/customer-svc`
- **Port:** `9101` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 72 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`GET /customers/{id}/shipping-address`, `GET /customers/{id}`, `POST /customers/{id}/addresses`, `POST /customers/{id}/points`, `POST /customers`

## Shared-library types it uses (6)

`common.Errors`, `customer.Address`, `customer.Customer`, `customer.CustomerRepositories`, `shared.Dtos`, `shared.PlatformConfig`

## Packages

- `dev.shopcore.dm.customer`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar customer-svc/target/dm-customer.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
