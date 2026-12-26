# Build 02: ShopCore as a distributed monolith

The same system split into 13 services the way it often goes wrong: one service per table,
every service on one shared database, one shared library holding every entity and DTO, and a
checkout that calls everyone synchronously, several times per cart line.

Nothing here is a straw man. Each choice is a common migration shortcut, and the code still works
and passes the same journeys as the monolith. That is exactly why distributed monoliths are hard
to spot without measuring.

## The 13 services (plus the shared database host)

| Folder | Service | Port | Split around |
|---|---|---|---|
| `database` | dm-database | 9100 (+ H2 TCP 9092) | hosts the ONE shared in-memory database, loads the seed |
| `customer-svc` | dm-customer | 9101 | customers, addresses tables |
| `catalog-svc` | dm-catalog | 9102 | products, variants, categories tables |
| `price-svc` | dm-price | 9103 | price_entries table |
| `promotion-svc` | dm-promotion | 9104 | promotions, coupons tables |
| `tax-svc` | dm-tax | 9105 | tax_rules table |
| `inventory-svc` | dm-inventory | 9106 | stock and reservation tables |
| `cart-svc` | dm-cart | 9107 | carts, cart_lines tables |
| `checkout-svc` | dm-checkout | 9108 | entry point: orchestrates everyone |
| `order-svc` | dm-order | 9109 | orders, order_lines tables |
| `payment-svc` | dm-payment | 9110 | payments table |
| `fraud-svc` | dm-fraud | 9111 | fraud rules (reads the payments table directly) |
| `shipping-svc` | dm-shipping | 9112 | carriers, shipments tables |
| `notification-svc` | dm-notification | 9113 | outbound_messages table |
| `platform-common` | (library) | - | every entity, repository and DTO, used by all services |

## Why this is a distributed monolith

These are the textbook signs, and each one can be seen in the code:

1. **One shared database.** `PlatformConfig` points every service at
   `jdbc:h2:tcp://127.0.0.1:9092/mem:shopcore`. Any service can read any table. `dm-fraud` reads
   payments, and `dm-shipping` reads orders.
2. **One shared model library.** `platform-common` holds every JPA entity (copied from the monolith
   by `tools/extract_platform_common.py`) plus `Dtos.java` with every request and response. A field
   change there means rebuilding and redeploying all 13 services together.
3. **Chatty synchronous calls.** For a 3-line cart, `CheckoutService` makes about 30 HTTP calls
   before it answers: catalog, price, promotion and tax per line, inventory per line, then
   shipping, payment (which also calls fraud), order, shipping again, coupon, cart, customer and
   notification.
4. **No transaction across the cut.** A declined card or a failed step is undone by hand with
   compensating calls. Anything that isn't undone waits for the stock hold to expire.
5. **Everyone is on the critical path.** Stopping almost any service, or the database host,
   fails 100% of checkouts. The failure drill measures this.

## How Fulcrum measures it

The probe in every service times each request and each outbound call, and the harness turns that
into the three signals for every boundary (cut) `caller -> callee`:

- **E, kinetic efficiency** = the callee's own work for that caller ÷ the time the caller waited
  for it. A pricing lookup that does 0.1 ms of work behind a 1 ms round trip has E ≈ 0.1. Calling it
  three times per checkout wastes 2.7 ms on every checkout.
- **S, semantic distinctness** = 1 − the share of feature changes that touched this service and
  another service of the same build. These are recorded as real patches in `changesets/`.
- **L, cognitive load (structural)** = min(1, coupling surface ÷ 20). The surface counts the shared
  domain types the service imports from `platform-common`, its synchronous dependencies and
  callers, plus 0.5 × its event links.
- **Deployment score** = (E + S + (1 − L)) ÷ 3, with bands: below 0.4 distributed monolith,
  0.4–0.7 at risk, above 0.7 optimal. The diagnostic RVx = r ÷ (1 + r), where
  r = E^1.2 × S ÷ (L^0.8 + 0.1).
- **DMC, distributed-monolith cost** = wasted wait per checkout, the sum over sync cuts of
  calls × (caller blocked − callee self). Multiply by checkouts per month for wasted compute time.

The numbers are in `results/RESULTS.md`. The article explains them.

## Build and run

```powershell
cd 02-distributed-monolith
mvn package                      # builds ../00-probe, platform-common and 14 jars
# start dm-database first, then the services, then dm-checkout (the harness does this for you)
java -jar database/target/dm-database.jar
java -jar customer-svc/target/dm-customer.jar
...
```

Shoppers use dm-cart (`:9107`) for carts and dm-checkout (`:9108`) for checkout. The paths and JSON
are the same as the monolith.

## Security notes

- Every service binds to `127.0.0.1`.
- The H2 TCP server is started without `-tcpAllowOthers`, so it only accepts local connections.
- There are no credentials in the code. The in-memory database uses H2's default local `sa`
  user, which is only reachable on loopback.
- In production, a shared database like this would also be a security problem: any service bug can
  read or alter every table.
