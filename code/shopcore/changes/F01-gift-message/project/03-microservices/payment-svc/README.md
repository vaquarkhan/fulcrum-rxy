# ms-payment

MS ms-payment: Payment: authorization, capture, refund, fraud rules

- **Module:** `03-microservices/payment-svc`
- **Port:** `9206` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 225 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`GET /payments/{orderRef}`, `POST /payments/authorize`

## Events it consumes

`OrderCancelled`, `ShipmentShipped`

## Packages

- `dev.shopcore.ms.payment`
- `dev.shopcore.ms.payment.api`
- `dev.shopcore.ms.payment.app`
- `dev.shopcore.ms.payment.domain`
- `dev.shopcore.ms.payment.events`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar payment-svc/target/ms-payment.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
