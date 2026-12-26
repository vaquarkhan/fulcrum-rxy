# ms-ordering

MS ms-ordering: Ordering: cart, checkout, orders (entry point)

- **Module:** `03-microservices/ordering-svc`
- **Port:** `9205` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 970 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`DELETE /carts/{id}/lines/{lineId}`, `GET /carts/{id}`, `GET /customers/{customerId}/orders`, `GET /orders/{id}/tracking`, `GET /orders/{id}`, `PATCH /carts/{id}/lines/{lineId}`, `POST /carts/{id}/lines`, `POST /carts`, `POST /checkout`, `POST /orders/{id}/cancel`

## Synchronous calls it makes

`ms-fulfilment`, `ms-inventory`, `ms-payment`, `ms-pricing`

## Events it publishes

- `OrderCancelled` -> ms-inventory,ms-payment,ms-pricing,ms-fulfilment,ms-customer,ms-notification
- `OrderPlaced` -> ms-customer,ms-pricing,ms-fulfilment,ms-notification

## Events it consumes

`CustomerUpserted`, `RateCardPublished`, `ShipmentShipped`, `VariantUpserted`

## Packages

- `dev.shopcore.ms.ordering`
- `dev.shopcore.ms.ordering.api`
- `dev.shopcore.ms.ordering.app`
- `dev.shopcore.ms.ordering.domain`
- `dev.shopcore.ms.ordering.events`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar ordering-svc/target/ms-ordering.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
