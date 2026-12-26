# ms-catalog

MS ms-catalog: Catalog: products, variants, categories

- **Module:** `03-microservices/catalog-svc`
- **Port:** `9202` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)
- **Code size:** 271 lines of Java (no blanks, comments, imports)

**Why this is a proper microservice:** it owns one bounded context and its own database, defines its own request and event shapes (no shared domain library), and talks to other services through at most a few batched calls plus events delivered by a transactional outbox.

## HTTP endpoints

`GET /products`, `GET /variants/snapshot`, `GET /variants/{id}`, `POST /products/{id}/retire`

## Events it publishes

- `VariantUpserted` -> ms-ordering

## Packages

- `dev.shopcore.ms.catalog`
- `dev.shopcore.ms.catalog.api`
- `dev.shopcore.ms.catalog.app`
- `dev.shopcore.ms.catalog.domain`
- `dev.shopcore.ms.catalog.seed`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar catalog-svc/target/ms-catalog.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
