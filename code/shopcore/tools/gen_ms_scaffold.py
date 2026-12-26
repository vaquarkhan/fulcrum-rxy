"""Write pom.xml and application.properties for the eight microservices, plus the build-folder
aggregator. Each service has its OWN in-memory database. Never touches Java sources.
Usage: python tools/gen_ms_scaffold.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS = os.path.join(ROOT, "03-microservices")
SERVICES = [  # folder, app, port, bounded context, events it publishes -> subscribers
    ("customer-svc", "ms-customer", 9201, "Customer: accounts, addresses, loyalty",
     {"CustomerUpserted": "ms-ordering,ms-notification"}),
    ("catalog-svc", "ms-catalog", 9202, "Catalog: products, variants, categories",
     {"VariantUpserted": "ms-ordering"}),
    ("pricing-svc", "ms-pricing", 9203, "Pricing: price list, promotions, coupons, tax", {}),
    ("inventory-svc", "ms-inventory", 9204, "Inventory: warehouses, stock, reservations", {}),
    ("ordering-svc", "ms-ordering", 9205, "Ordering: cart, checkout, orders (entry point)",
     {"OrderPlaced": "ms-customer,ms-pricing,ms-fulfilment,ms-notification",
      "OrderCancelled": "ms-inventory,ms-payment,ms-pricing,ms-fulfilment,ms-customer,ms-notification"}),
    ("payment-svc", "ms-payment", 9206, "Payment: authorization, capture, refund, fraud rules", {}),
    ("fulfilment-svc", "ms-fulfilment", 9207, "Fulfilment: carriers, rate card, shipments",
     {"ShipmentShipped": "ms-inventory,ms-payment,ms-ordering,ms-notification",
      "RateCardPublished": "ms-ordering"}),
    ("notification-svc", "ms-notification", 9208, "Notification: customer messages", {}),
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
  <name>MS {app}: {desc}</name>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-data-jpa</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-validation</artifactId>
    </dependency>
    <dependency>
      <groupId>com.h2database</groupId>
      <artifactId>h2</artifactId>
      <scope>runtime</scope>
    </dependency>
    <dependency>
      <groupId>dev.shopcore</groupId>
      <artifactId>ms-messaging</artifactId>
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

PROPS = """spring.application.name={app}
server.port=${{PORT:{port}}}
server.address=${{SERVER_ADDRESS:127.0.0.1}}
# this service's OWN database; no other service can reach it
spring.datasource.url=jdbc:h2:mem:{db};DB_CLOSE_DELAY=-1;LOCK_TIMEOUT=10000
spring.datasource.username=sa
spring.datasource.password=
spring.datasource.hikari.maximum-pool-size=12
spring.jpa.hibernate.ddl-auto=create
spring.jpa.open-in-view=false
shopcore.seed.enabled=true
spring.main.banner-mode=off
logging.level.root=WARN
logging.level.dev.shopcore=INFO
{subs}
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
  <artifactId>build-03-microservices</artifactId>
  <packaging>pom</packaging>
  <name>Build 03: ShopCore microservices, 8 bounded contexts (run "mvn package" in this folder)</name>
  <modules>
    <module>../00-probe</module>
    <module>messaging</module>
{modules}
  </modules>
</project>
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


for folder, app, port, desc, pubs in SERVICES:
    base = os.path.join(MS, folder)
    write(os.path.join(base, "pom.xml"), POM.format(app=app, desc=desc))
    subs = "\n".join(f"messaging.subscribers.{t}={s}" for t, s in pubs.items())
    if subs:
        subs = "# events this service publishes, and who receives them\n" + subs
    write(os.path.join(base, "src", "main", "resources", "application.properties"),
          PROPS.format(app=app, port=port, db=app.replace("-", "_"), subs=subs))
write(os.path.join(MS, "pom.xml"), AGG.format(modules="\n".join(f"    <module>{s[0]}</module>" for s in SERVICES)))
print("wrote", len(SERVICES), "MS service scaffolds")
