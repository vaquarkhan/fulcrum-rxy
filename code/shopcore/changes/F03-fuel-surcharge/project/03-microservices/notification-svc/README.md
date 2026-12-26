# ms-notification

MS ms-notification: Notification: customer messages

- **Module:** `03-microservices/notification-svc`
- **Port:** `9208` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 202 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## Synchronous calls it makes

`ms-customer`

## Events it consumes

`CustomerUpserted`, `OrderCancelled`, `OrderPlaced`, `ShipmentShipped`

## Packages

- `dev.shopcore.ms.notification`
- `dev.shopcore.ms.notification.app`
- `dev.shopcore.ms.notification.domain`
- `dev.shopcore.ms.notification.events`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar notification-svc/target/ms-notification.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
