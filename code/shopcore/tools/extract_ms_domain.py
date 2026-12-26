"""Copy each bounded context's domain model out of the monolith into the microservice that owns it.

This is the "extract service" refactoring: the context's entities (and, for pricing and payment,
its pure application logic) move into one service, nothing else does. Every service gets ONLY its
own context, so no other service can see or depend on those classes.

  monolith customer/*                  -> ms-customer   dev.shopcore.ms.customer.domain
  monolith catalog/* (model)           -> ms-catalog    dev.shopcore.ms.catalog.domain
  monolith pricing/* (model + service) -> ms-pricing    dev.shopcore.ms.pricing.domain / .app / .api
  monolith inventory/* (model)         -> ms-inventory  dev.shopcore.ms.inventory.domain
  monolith cart + ordering (model)     -> ms-ordering   dev.shopcore.ms.ordering.domain
  monolith payment/* (model + service) -> ms-payment    dev.shopcore.ms.payment.domain / .app
  monolith fulfilment model            -> ms-fulfilment dev.shopcore.ms.fulfilment.domain

Domain exceptions are mapped to the shared error convention (Problems.Problem). Re-runnable.
Usage: python tools/extract_ms_domain.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_platform_common import publicize  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "01-monolith", "shopcore-monolith", "src", "main", "java", "dev", "shopcore", "monolith")
MS = os.path.join(ROOT, "03-microservices")

# (monolith file, service folder, target package)
PLAN = [
    ("customer/Customer.java", "customer-svc", "dev.shopcore.ms.customer.domain"),
    ("customer/Address.java", "customer-svc", "dev.shopcore.ms.customer.domain"),
    ("customer/CustomerRepositories.java", "customer-svc", "dev.shopcore.ms.customer.domain"),
    ("catalog/Category.java", "catalog-svc", "dev.shopcore.ms.catalog.domain"),
    ("catalog/Product.java", "catalog-svc", "dev.shopcore.ms.catalog.domain"),
    ("catalog/Variant.java", "catalog-svc", "dev.shopcore.ms.catalog.domain"),
    ("catalog/CatalogRepositories.java", "catalog-svc", "dev.shopcore.ms.catalog.domain"),
    ("pricing/PricingModel.java", "pricing-svc", "dev.shopcore.ms.pricing.domain"),
    ("pricing/PricingRepositories.java", "pricing-svc", "dev.shopcore.ms.pricing.domain"),
    ("pricing/PricingService.java", "pricing-svc", "dev.shopcore.ms.pricing.app"),
    ("pricing/PricingController.java", "pricing-svc", "dev.shopcore.ms.pricing.api"),
    ("inventory/InventoryModel.java", "inventory-svc", "dev.shopcore.ms.inventory.domain"),
    ("inventory/InventoryRepositories.java", "inventory-svc", "dev.shopcore.ms.inventory.domain"),
    ("cart/Cart.java", "ordering-svc", "dev.shopcore.ms.ordering.domain"),
    ("ordering/Order.java", "ordering-svc", "dev.shopcore.ms.ordering.domain"),
    ("payment/Payment.java", "payment-svc", "dev.shopcore.ms.payment.domain"),
    ("payment/PaymentService.java", "payment-svc", "dev.shopcore.ms.payment.app"),
    ("fulfilment/FulfilmentModel.java", "fulfilment-svc", "dev.shopcore.ms.fulfilment.domain"),
]

ERRORS = [
    (r"new\s+(?:dev\.shopcore\.monolith\.common\.)?Errors\.NotFound\(", "Problems.Problem.notFound("),
    (r"new\s+(?:dev\.shopcore\.monolith\.common\.)?Errors\.Conflict\(", "Problems.Problem.conflict("),
    (r"new\s+(?:dev\.shopcore\.monolith\.common\.)?Errors\.BusinessRule\(", "Problems.Problem.rule("),
]


def convert(text: str, pkg: str, svc_root_pkg: str) -> str:
    text = re.sub(r"^package [\w.]+;", f"package {pkg};", text, count=1, flags=re.M)
    text = text.replace("import dev.shopcore.monolith.common.Errors;", "import dev.shopcore.messaging.Problems;")
    for pat, rep in ERRORS:
        text = re.sub(pat, rep, text)
    if "Problems.Problem" in text and "import dev.shopcore.messaging.Problems;" not in text:
        text = re.sub(r"(^package [\w.]+;\n)", r"\1\nimport dev.shopcore.messaging.Problems;", text, count=1, flags=re.M)
    # references between copied files of the same service
    for ctx in ("customer", "catalog", "pricing", "inventory", "cart", "ordering", "payment", "fulfilment"):
        text = text.replace(f"dev.shopcore.monolith.{ctx}.", f"{svc_root_pkg}.domain.")
    return publicize(text)


def main() -> int:
    n = 0
    for rel, svc, pkg in PLAN:
        with open(os.path.join(SRC, rel), encoding="utf-8") as f:
            text = f.read()
        root_pkg = ".".join(pkg.split(".")[:4])
        out = convert(text, pkg, root_pkg)
        if pkg.endswith(".app") or pkg.endswith(".api"):
            extra = f"\nimport {root_pkg}.domain.*;" + (f"\nimport {root_pkg}.app.*;" if pkg.endswith(".api") else "")
            out = re.sub(r"(^package [\w.]+;\n)", lambda m: m.group(1) + extra, out, count=1, flags=re.M)
        dest = os.path.join(MS, svc, "src", "main", "java", *pkg.split("."), os.path.basename(rel))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        n += 1
    print(f"copied {n} files into the owning microservices")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
