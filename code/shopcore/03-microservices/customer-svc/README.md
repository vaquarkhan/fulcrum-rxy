# ms-customer

MS ms-customer: Customer: accounts, addresses, loyalty

- **Module:** `03-microservices/customer-svc`
- **Port:** `9201` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 326 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`GET /customers/snapshot`, `GET /customers/{id}`, `POST /customers/{id}/addresses`, `POST /customers`

## Events it publishes

- `CustomerUpserted` -> ms-ordering,ms-notification

## Events it consumes

`OrderCancelled`, `OrderPlaced`

## Packages

- `dev.shopcore.ms.customer`
- `dev.shopcore.ms.customer.api`
- `dev.shopcore.ms.customer.app`
- `dev.shopcore.ms.customer.domain`
- `dev.shopcore.ms.customer.events`
- `dev.shopcore.ms.customer.seed`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar customer-svc/target/ms-customer.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
