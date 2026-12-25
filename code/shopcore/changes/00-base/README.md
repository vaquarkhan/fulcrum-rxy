# 00-base

**State:** the three builds before any feature was added.

## Build and run this exact state

```powershell
cd project
mvn package                       # all three builds, with tests
cd 02-distributed-monolith; mvn package   # or one build on its own
```

Run a build's jars with `java -jar <module>/target/<artifact>.jar`; ports are in each module's `application.properties`. The measured experiment runs from the top folder with `python harness/run_experiment.py`.
