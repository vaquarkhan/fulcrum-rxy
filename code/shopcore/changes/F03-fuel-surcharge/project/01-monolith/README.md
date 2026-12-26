# Build 01: ShopCore monolith

One Spring Boot application, nine bounded contexts as Java packages, one in-memory H2 database.
This is the baseline: the same business rules the other two builds implement, with no network
between them.

## What it does

ShopCore is the order platform of an online retailer. A shopper opens a cart, adds items and
checks out. Checkout runs every part of the business in one database transaction:

| Package (`dev.shopcore.monolith.*`) | Bounded context | Owns |
|---|---|---|
| `customer` | Customer | accounts, addresses, loyalty tier and points |
| `catalog` | Catalog | categories, products, variants (size, colour, weight) |
| `pricing` | Pricing | price list, promotions (category %, buy X get Y, cart threshold), coupons, tax by region and tax class |
| `inventory` | Inventory | warehouses, stock per variant, reservations with expiry, low-stock alerts |
| `cart` | Cart | carts and lines with quantity rules |
| `ordering` | Ordering | orders, order lines, state machine PLACED, PAID, ALLOCATED, SHIPPED, DELIVERED, CANCELLED |
| `payment` | Payment | authorization, capture, void and refund, fraud rules (amount and velocity), decline audit |
| `fulfilment` | Fulfilment | carriers and rate cards, zone pricing, shipments per warehouse |
| `notification` | Notification | message outbox (email), templates, dispatcher |
| `checkout` | (application) | the checkout use case that orchestrates the contexts |
| `seed` | (test data) | 1,000 customers, 300 products x 3 variants, 3 warehouses, 5 tax regions, 3 carriers |

## Why this is a monolith

- **One deployable.** All nine contexts ship and scale together.
- **One database and one transaction.** If payment is declined, the stock hold, the coupon use and
  the order rows roll back together. No compensation code is needed.
- **In-process calls.** `CheckoutService` calls `PricingService`, `InventoryService`, and the other
  services as plain Java method calls. A call costs nanoseconds, not a network round trip.
- **Modular inside.** Each context keeps its entities in its own package, and other contexts use
  its service API (for example `CatalogService.VariantInfo`) rather than its tables. That makes it
  a good monolith to split, and the next two builds split it in two different ways.

## Checkout, step by step (`checkout/CheckoutService.java`)

1. Load the cart, the customer and the shipping address.
2. Load all variants in one query.
3. Price the cart: list price, then line promotions, then cart promotions, then the loyalty %,
   then the coupon, then tax per line by region and tax class.
4. Reserve stock, one warehouse per line, preferring the shopper's region. Rows are locked in id
   order, so concurrent checkouts can't deadlock.
5. Price shipping from the warehouses that will ship: the cheapest carrier, zone 1 or 2.
6. Authorize the card. A declined card throws, and everything above rolls back.
7. Write the order and its lines, open shipments, redeem the coupon, close the cart.
8. After the commit, earn loyalty points and queue the confirmation email.

## How Fulcrum sees it

The monolith has no network boundaries, so E, S and L are not scored here. It supplies the
reference outcomes (latency, CPU, cost per checkout) for the other two builds. See
`results/RESULTS.md` and the article.

## Build, test, run

```powershell
cd 01-monolith
mvn package                       # builds ../00-probe and the app; runs CheckoutFlowTest (4 tests)
java -jar shopcore-monolith/target/shopcore-monolith.jar   # listens on 127.0.0.1:9000
```

`CheckoutFlowTest` covers:

- the full lifecycle (checkout, ship, refuse a late cancel)
- a declined card rolling back the stock hold
- coupon use plus cancellation returning stock and voiding the payment
- validation errors returned as problem details

## API (same paths and JSON in all three builds)

| Method | Path | Purpose |
|---|---|---|
| POST | `/carts` | open a cart `{customerId}` |
| POST | `/carts/{id}/lines` | add `{variantId, qty}` |
| PATCH, DELETE | `/carts/{id}/lines/{lineId}` | change or remove a line |
| POST | `/checkout` | `{cartId, addressId?, couponCode?, cardToken}` |
| GET | `/orders/{id}`, `/customers/{id}/orders` | order and history |
| POST | `/orders/{id}/cancel` | cancel before shipping |
| POST | `/shipments/{orderRef}/ship` | warehouse hand-over (captures payment) |
| GET | `/probe/metrics` | timing counters used by the experiment |

## Security notes

The app binds to `127.0.0.1` by default (`SERVER_ADDRESS`). Card tokens are validated by pattern,
and only their last four characters are stored. Errors are RFC 9457 problem details with no stack
traces. There are no credentials in the code. H2 runs in memory with the default local `sa` user,
which is only reachable inside the process.
