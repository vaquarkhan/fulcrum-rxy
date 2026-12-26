# dm-fraud

DM dm-fraud: fraud rules (reads the payments table directly)

- **Module:** `02-distributed-monolith/fraud-svc`
- **Port:** `9111` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 37 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`POST /fraud/check`

## Shared-library types it uses (5)

`customer.Customer`, `customer.CustomerRepositories`, `shared.Dtos`, `shared.PlatformConfig`, `shared.SharedRepositories`

## Packages

- `dev.shopcore.dm.fraud`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar fraud-svc/target/dm-fraud.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
