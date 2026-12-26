# ms-fulfilment

MS ms-fulfilment: Fulfilment: carriers, rate card, shipments

- **Module:** `03-microservices/fulfilment-svc`
- **Port:** `9207` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 306 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`GET /rate-card`, `GET /shipments/{ref}`, `POST /shipments/{ref}/ship`, `PUT /carriers/{code}`

## Events it publishes

- `RateCardPublished` -> ms-ordering
- `ShipmentShipped` -> ms-inventory,ms-payment,ms-ordering,ms-notification

## Events it consumes

`OrderCancelled`, `OrderPlaced`

## Packages

- `dev.shopcore.ms.fulfilment`
- `dev.shopcore.ms.fulfilment.api`
- `dev.shopcore.ms.fulfilment.app`
- `dev.shopcore.ms.fulfilment.domain`
- `dev.shopcore.ms.fulfilment.events`
- `dev.shopcore.ms.fulfilment.seed`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar fulfilment-svc/target/ms-fulfilment.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
