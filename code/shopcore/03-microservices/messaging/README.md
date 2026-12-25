# messaging

MS messaging: transactional outbox, idempotent inbox, HTTP event delivery (no domain types)

- **Module:** `03-microservices/messaging`
- **Library** (not deployed on its own)
- **Code size:** 337 lines of Java (no blanks, comments, imports)

## HTTP endpoints

`POST /events`

## Packages

- `dev.shopcore.messaging`

## Build and run

```powershell
cd 03-microservices
mvn package
java -jar messaging/target/messaging.jar
```

Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.
