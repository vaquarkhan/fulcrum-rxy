# Build 03: ShopCore as microservices (split by bounded context)

The same system split along its bounded contexts. Each of the 8 services owns its data in its own
database, has no shared domain library, and the checkout waits for only three batched calls.
Everything else happens through events, delivered by a transactional outbox.

## The 8 services

| Folder | Service | Port | Owns | Publishes |
|---|---|---|---|---|
| `customer-svc` | ms-customer | 9201 | customers, addresses, loyalty | CustomerUpserted |
| `catalog-svc` | ms-catalog | 9202 | products, variants, categories | VariantUpserted |
| `pricing-svc` | ms-pricing | 9203 | prices, promotions, coupons, tax | - |
| `inventory-svc` | ms-inventory | 9204 | warehouses, stock, reservations | - |
| `ordering-svc` | ms-ordering | 9205 | carts, checkout, orders (entry point) | OrderPlaced, OrderCancelled |
| `payment-svc` | ms-payment | 9206 | payments, fraud rules | - |
| `fulfilment-svc` | ms-fulfilment | 9207 | carriers, rate card, shipments | ShipmentShipped, RateCardPublished |
| `notification-svc` | ms-notification | 9208 | contacts copy, messages | - |
| `messaging` | (library) | - | outbox, inbox, HTTP delivery, error format; no domain types | - |

Every service uses the same internal layout:

| Package | Holds |
|---|---|
| `domain` | the entities and repositories of its own context, extracted from the monolith by `tools/extract_ms_domain.py` |
| `app` | use cases |
| `api` | REST controllers |
| `events` | handlers for events it consumes |
| `seed` | its slice of the test population |

## Why these are proper microservices

1. **Split by bounded context, not by table.** Everything that changes together lives together:
   cart, checkout and orders are one service, and prices, promotions, coupons and tax are another.
2. **Each service owns its database.** There is no shared schema. Other services keep read-only
   copies of what they need (`ordering-svc/domain/Replicas.java`: customer tier and addresses,
   variant tax class and weight, carrier rate card). The owners' events keep those copies current.
3. **No shared domain library.** Each service defines its own request and event shapes. The
   `messaging` library is plumbing only (it would be Kafka or SNS/SQS in production).
4. **Three batched synchronous calls per checkout,** because the shopper needs the answer:
   the price quote (one call for the whole cart), the stock reservation (one call) and the payment
   authorization (one call). Shipping is priced from the local rate-card copy.
5. **Everything else is an event.** OrderPlaced is written to the outbox in the same local
   transaction as the order, so it is never lost and never sent for a rolled-back order. Points,
   coupon counting, shipment allocation and email all follow from it. Consumers are idempotent:
   each event id is handled once.
6. **Failure stays local.** If notification, customer, catalog or fulfilment is down, checkouts
   still succeed and the outbox delivers later. Only the three services the checkout must hear
   from are on the critical path.

## Honest trade-offs

- **Eventual consistency.** A tier change or a retired variant reaches ordering after its event is
  delivered (tens of milliseconds locally).
- **Compensation.** A declined card releases the stock hold with one compensating call. If that
  call fails, the hold expires after 15 minutes.
- **Coupon use is counted from OrderPlaced,** a bounded and accepted window for over-use.
- **Not everything stays independent.** A feature that needs data across contexts still crosses
  a boundary, and Fulcrum's S shows it. See the feature change sets and the article.

## How Fulcrum measures it

Measurement is identical to build 02 (see `02-distributed-monolith/README.md`). An event cut's E
counts only the outbox insert as the caller's wait, because the request thread does not wait for
delivery. L counts event links at half weight.

## Build and run

```powershell
cd 03-microservices
mvn package                     # ../00-probe, messaging and 8 services
# start the owners first and ordering last (ordering loads its replicas at start-up)
java -jar customer-svc/target/ms-customer.jar
...
java -jar ordering-svc/target/ms-ordering.jar     # shopper API on :9205
```

## Security notes

- Every service binds to `127.0.0.1`.
- Each in-memory database is reachable only inside its own process.
- The `/events` endpoint is internal. In production it would sit behind service-to-service
  authentication (mTLS or IAM). Here it is reachable only on loopback.
- There are no credentials in the code.
