# Run the proof on AWS (Terraform)

One temporary EC2 instance runs all three builds, one after another, on the same hardware. It
uploads the raw results to a private S3 bucket and terminates itself. You download the results
and run the same analysis as locally.

## Layout

```
aws/
  make_bundle.py                 zips jars + harness + sources for the runner
  terraform/
    modules/
      proof_bucket/              private, versioned, encrypted, TLS-only bucket with expiry
      runner/                    least-privilege role, no-inbound security group, IMDSv2 EC2, user data
    envs/
      dev/                       wires the modules into the default VPC of a dev account
        terraform.tfvars.example copy to terraform.tfvars (git-ignored) and fill in
        backend.hcl.example      optional remote state settings
```

## Security choices (and why)

| Control | Where | Why |
|---|---|---|
| No credentials, account IDs or state in the repo | `envs/dev/variables.tf`, `.gitignore` | your profile and account id come from your machine (`terraform.tfvars` is ignored) |
| `allowed_account_ids` | `envs/dev/main.tf` provider | Terraform refuses to act on any other account, so a wrong profile can't touch prod |
| No inbound rules, no SSH key | `modules/runner` | nothing can connect to the instance; services bind to 127.0.0.1 on it too |
| Instance role reads `bundle/*`, writes `results/*` in one bucket | `modules/runner` | least privilege; no list, no delete, no other bucket |
| IMDSv2 only, hop limit 1 | `modules/runner` | blocks SSRF-style credential theft |
| Encrypted root volume, deleted on termination | `modules/runner` | no data left behind |
| Bucket: public access blocked, owner-enforced, SSE, versioned, TLS-only policy, 7-day expiry | `modules/proof_bucket` | private and temporary by default |
| Hard stop (`max_runtime_minutes`) + `shutdown` behaviour `terminate` | `modules/runner` | cost cannot run away even if the run hangs |

## Steps

```powershell
# 1. build locally and make the bundle
mvn package
python aws/make_bundle.py                          # -> results/aws/fulcrum-proof.zip

# 2. configure (once)
cd aws/terraform/envs/dev
copy terraform.tfvars.example terraform.tfvars     # use YOUR profile, YOUR 12-digit account id, YOUR region, and YOUR instance type
terraform init
terraform plan -out run.tfplan
terraform apply run.tfplan                         # creates bucket, uploads bundle, starts runner

# 3. wait (about 60-90 minutes for 3 repeats), then fetch and analyze
terraform output -raw fetch_results | Invoke-Expression
tar -xzf ../../../../results/aws/results.tgz -C ../../../../
cd ../../../..
python harness/analyze.py --raw results/aws/raw --out results/aws --run 1

# 4. remove everything
cd aws/terraform/envs/dev
terraform destroy
```

**Cost:** one on-demand instance of the type you choose, for at most `max_runtime_minutes` (default
150), plus a few MB of S3. Check your region's on-demand price for that type; the hard stop caps the
total. Pass that price per vCPU-hour to `harness/analyze.py --vcpu-hour-usd` so the cost figures match
your run.

## Further reading

- Paper: [Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index](https://zenodo.org/records/23284522)
- Free book, *Microservices Recipes: The Architect's Field Guide*: [read online](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/), [source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook)
- Code, calculator and lab: [fulcrum-rxy](https://github.com/vaquarkhan/fulcrum-rxy), [calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html), [lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html)

---

*© 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), service request 1-15279518201.*
