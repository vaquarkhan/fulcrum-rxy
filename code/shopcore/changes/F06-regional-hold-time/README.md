# F06-regional-hold-time

**Change:** Stock holds last 30 minutes in regions served by slower carriers (IL, WA), 15 elsewhere.

## Modules each build had to touch

| Build | Modules changed | Count |
|---|---|---|
| Monolith | shopcore-monolith | 1 |
| Distributed monolith | inventory-svc | 1 |
| Microservices | inventory-svc | 1 |

A feature that touches more than one module of the same build is a co-change; that is what lowers Semantic Distinctness (S). See `change.patch` for the exact diff.

## Build and run this exact state

```powershell
cd project
mvn package                       # all three builds, with tests
cd 02-distributed-monolith; mvn package   # or one build on its own
```

Run a build's jars with `java -jar <module>/target/<artifact>.jar`; ports are in each module's `application.properties`. The measured experiment runs from the top folder with `python harness/run_experiment.py`.
