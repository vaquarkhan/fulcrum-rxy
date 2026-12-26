"""Create 02-distributed-monolith/platform-common from the monolith, the way teams usually do it:
copy every entity and repository into one shared library that all services depend on.

Re-runnable. It only writes under 02-distributed-monolith/platform-common/src/main/java.
Changes made while copying:
  - package dev.shopcore.monolith.<ctx> -> dev.shopcore.platform.<ctx>
  - package-private methods and constructors become public (other services now call them)
Files that are application logic in the monolith (services, controllers, checkout, seeder) are NOT copied.
"""
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "01-monolith", "shopcore-monolith", "src", "main", "java", "dev", "shopcore", "monolith")
DST = os.path.join(ROOT, "02-distributed-monolith", "platform-common", "src", "main", "java", "dev", "shopcore", "platform")
COPY = [
    "common/Errors.java", "common/Events.java", "common/ApiExceptionHandler.java",
    "customer/Customer.java", "customer/Address.java", "customer/CustomerRepositories.java",
    "catalog/Category.java", "catalog/Product.java", "catalog/Variant.java", "catalog/CatalogRepositories.java",
    "pricing/PricingModel.java", "pricing/PricingRepositories.java",
    "inventory/InventoryModel.java", "inventory/InventoryRepositories.java",
    "cart/Cart.java", "ordering/Order.java", "payment/Payment.java", "fulfilment/FulfilmentModel.java",
]
MEMBER = re.compile(r"^(\s{4}|\s{8})(static\s+)?(?!return\b|new\b|throw\b|else\b|case\b)"
                    r"([A-Z][\w.<>, ]*|void|long|int|boolean)\s+(\w+)\s*\(")
CTOR = re.compile(r"^(\s{4}|\s{8})([A-Z]\w*)\s*\((?!\))")


def publicize(text: str) -> str:
    enums = set(re.findall(r"\benum\s+(\w+)", text))   # enum constructors may not be public
    out = []
    for line in text.splitlines():
        m = CTOR.match(line)
        if m and m.group(2) in enums:
            out.append(line)
            continue
        stripped = line.lstrip()
        if not stripped.startswith(("public", "private", "protected", "@", "//", "*", "/*", "return", "if", "for",
                                    "while", "switch", "throw", "yield", "try", "}", "else", "case", "default")):
            if MEMBER.match(line) and line.rstrip().endswith("{"):
                line = re.sub(r"^(\s+)", r"\1public ", line, count=1)
            elif CTOR.match(line) and line.rstrip().endswith("{"):
                line = re.sub(r"^(\s+)", r"\1public ", line, count=1)
        out.append(line)
    return "\n".join(out) + "\n"


def main() -> int:
    for rel in COPY:          # overwrite the copied files only; hand-written files under shared/ stay
        with open(os.path.join(SRC, rel), encoding="utf-8") as f:
            text = f.read()
        text = text.replace("dev.shopcore.monolith", "dev.shopcore.platform")
        text = publicize(text)
        text = text.replace("@RestControllerAdvice\npublic class ApiExceptionHandler", "@RestControllerAdvice\npublic class ApiExceptionHandler")
        dest = os.path.join(DST, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    # the same seed data, loaded by dm-database into the shared database
    with open(os.path.join(SRC, "seed", "DemoData.java"), encoding="utf-8") as f:
        seed = f.read()
    seed = seed.replace("package dev.shopcore.monolith.seed;", "package dev.shopcore.dm.database;")
    seed = seed.replace("import dev.shopcore.monolith.fulfilment.FulfilmentService;",
                        "import dev.shopcore.platform.shared.SharedRepositories;")
    seed = seed.replace("FulfilmentService.Carriers", "SharedRepositories.Carriers")
    seed = seed.replace("dev.shopcore.monolith", "dev.shopcore.platform")
    seed_dest = os.path.join(ROOT, "02-distributed-monolith", "database", "src", "main", "java", "dev", "shopcore", "dm",
                             "database", "DemoData.java")
    os.makedirs(os.path.dirname(seed_dest), exist_ok=True)
    with open(seed_dest, "w", encoding="utf-8", newline="\n") as f:
        f.write(seed)
    print(f"platform-common: {len(COPY)} files copied from the monolith; seed copied to dm-database")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
