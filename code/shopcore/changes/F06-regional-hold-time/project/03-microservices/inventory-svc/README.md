# ms-inventory

MS ms-inventory: Inventory: warehouses, stock, reservations

- **Module:** `03-microservices/inventory-svc`
- **Port:** `9204` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 373 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`DELETE /reservations/{ref}`, `GET /inventory/{variantId}`, `POST /reservations`

## Events it consumes

`OrderCancelled`, `ShipmentShipped`

## Packages

- `dev.shopcore.ms.inventory`
- `dev.shopcore.ms.inventory.api`
- `dev.shopcore.ms.inventory.app`
- `dev.shopcore.ms.inventory.domain`
- `dev.shopcore.ms.inventory.events`
- `dev.shopcore.ms.inventory.seed`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar inventory-svc/target/ms-inventory.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
