"""Write pom.xml and application.properties for every distributed-monolith service, plus the
build-folder aggregator pom. They differ only in name, port and role. Never touches Java sources.
Usage: python tools/gen_dm_scaffold.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DM = os.path.join(ROOT, "02-distributed-monolith")
SERVICES = [  # folder, app name, port, what it was split around
    ("database", "dm-database", 9100, "hosts the ONE shared database (H2 over TCP) and loads the seed data"),
    ("customer-svc", "dm-customer", 9101, "customers and addresses tables"),
    ("catalog-svc", "dm-catalog", 9102, "products, variants, categories tables"),
    ("price-svc", "dm-price", 9103, "price_entries table"),
    ("promotion-svc", "dm-promotion", 9104, "promotions and coupons tables"),
    ("tax-svc", "dm-tax", 9105, "tax_rules table"),
    ("inventory-svc", "dm-inventory", 9106, "stock and reservation tables"),
    ("cart-svc", "dm-cart", 9107, "carts and cart_lines tables"),
    ("checkout-svc", "dm-checkout", 9108, "entry point; orchestrates every other service synchronously"),
    ("order-svc", "dm-order", 9109, "orders and order_lines tables"),
    ("payment-svc", "dm-payment", 9110, "payments table"),
    ("fraud-svc", "dm-fraud", 9111, "fraud rules (reads the payments table directly)"),
    ("shipping-svc", "dm-shipping", 9112, "carriers and shipments tables"),
    ("notification-svc", "dm-notification", 9113, "outbound_messages table"),
]

POM = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>dev.shopcore</groupId>
    <artifactId>shopcore-parent</artifactId>
    <version>1.0.0</version>
    <relativePath>../../pom.xml</relativePath>
  </parent>
  <artifactId>{app}</artifactId>
  <name>DM {app}: {desc}</name>
  <dependencies>
    <dependency>
      <groupId>dev.shopcore</groupId>
      <artifactId>platform-common</artifactId>
      <version>${{project.version}}</version>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>
  <build>
    <finalName>{app}</finalName>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
"""

PROPS_CLIENT = """spring.application.name={app}
server.port=${{PORT:{port}}}
server.address=${{SERVER_ADDRESS:127.0.0.1}}
# connects to the ONE shared database hosted by dm-database (see Topology.sharedDatabaseUrl)
dm.shared-db=client
spring.jpa.hibernate.ddl-auto=none
spring.jpa.open-in-view=false
spring.main.banner-mode=off
logging.level.root=WARN
"""

PROPS_DB = """spring.application.name=dm-database
server.port=${PORT:9100}
server.address=${SERVER_ADDRESS:127.0.0.1}
# this process owns the in-memory database and serves it to every other service over TCP
dm.shared-db=server
spring.datasource.url=jdbc:h2:mem:shopcore;DB_CLOSE_DELAY=-1;LOCK_TIMEOUT=10000
spring.datasource.username=sa
spring.datasource.password=
spring.jpa.hibernate.ddl-auto=create
spring.jpa.open-in-view=false
shopcore.seed.enabled=true
spring.main.banner-mode=off
logging.level.root=WARN
logging.level.dev.shopcore=INFO
"""

AGG = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>dev.shopcore</groupId>
    <artifactId>shopcore-parent</artifactId>
    <version>1.0.0</version>
    <relativePath>../pom.xml</relativePath>
  </parent>
  <artifactId>build-02-distributed-monolith</artifactId>
  <packaging>pom</packaging>
  <name>Build 02: ShopCore distributed monolith, 13 services + shared DB (run "mvn package" in this folder)</name>
  <modules>
    <module>../00-probe</module>
    <module>platform-common</module>
{modules}
  </modules>
</project>
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


for folder, app, port, desc in SERVICES:
    base = os.path.join(DM, folder)
    write(os.path.join(base, "pom.xml"), POM.format(app=app, desc=desc))
    props = PROPS_DB if app == "dm-database" else PROPS_CLIENT.format(app=app, port=port)
    write(os.path.join(base, "src", "main", "resources", "application.properties"), props)
write(os.path.join(DM, "pom.xml"), AGG.format(modules="\n".join(f"    <module>{f}</module>" for f, *_ in SERVICES)))
print("wrote", len(SERVICES), "DM service scaffolds")
