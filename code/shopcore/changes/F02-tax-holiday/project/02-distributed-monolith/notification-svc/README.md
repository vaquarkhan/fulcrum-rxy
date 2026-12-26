# dm-notification

DM dm-notification: outbound_messages table

- **Module:** `02-distributed-monolith/notification-svc`
- **Port:** `9113` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 36 lines of Java (no blanks, comments, imports)

**Why this is part of a distributed monolith:** it was split around a table, not a business capability. It reads and writes the one shared database through `platform-common`, compiles against the shared entity and DTO library, and is on the synchronous path of the checkout. A schema or DTO change anywhere forces it to be rebuilt and redeployed.

## HTTP endpoints

`POST /notifications`

## Synchronous calls it makes

`dm-customer`

## Shared-library types it uses (4)

`shared.Dtos`, `shared.PlatformConfig`, `shared.Remote`, `shared.SharedRepositories`

## Packages

- `dev.shopcore.dm.notification`

## Build and run

```powershell
cd 02-distributed-monolith
mvn package
java -jar notification-svc/target/dm-notification.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
