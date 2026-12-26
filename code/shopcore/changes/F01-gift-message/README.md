# F01-gift-message

**Change:** A shopper can add a gift message (up to 140 characters) printed on the packing slip.

## Modules each build had to touch

| Build | Modules changed | Count |
|---|---|---|
| Monolith | shopcore-monolith | 1 |
| Distributed monolith | checkout-svc, order-svc, platform-common | 3 |
| Microservices | ordering-svc | 1 |

A feature that touches more than one module of the same build is a co-change; that is what lowers Semantic Distinctness (S). See `change.patch` for the exact diff.

## Build and run this exact state

```powershell
cd project
mvn package                       # all three builds, with tests
cd 02-distributed-monolith; mvn package   # or one build on its own
```

Run a build's jars with `java -jar <module>/target/<artifact>.jar`; ports are in each module's `application.properties`. The measured experiment runs from the top folder with `python harness/run_experiment.py`.
