# Design: FEAT-007 Order discounts

## Components and data flow

```mermaid
flowchart LR
  %% interface: place order
  %% interface: apply coupon
  client[Client] -->|POST /orders| api[Orders API]
  client -->|POST /orders/id/coupons| api
  api --> discount[Discount rule]
  api --> db[(Orders table)]
```

## Key interaction

```mermaid
sequenceDiagram
  %% interface: place order
  participant C as Client
  participant A as Orders API
  C->>A: POST /orders (total 1000)
  A-->>C: 201 with the 10% discounted total
```

## Design trace

| Screen | Element | Rule | API field | Component |
|---|---|---|---|---|
| - | total | R-007.1 | order.total | discount rule |
| - | discount | R-007.1 | order.discount | discount rule |
| - | coupon code | R-007.2 | coupon.code | coupon service |

## Building blocks

| Field | Kind | Standard | Library | Package | Source |
|---|---|---|---|---|---|
| total | money | ISO 4217, two decimal places | decimal | - | https://docs.python.org/3/library/decimal.html |
| discount | money | ISO 4217, two decimal places | decimal | - | https://docs.python.org/3/library/decimal.html |
| coupon code | text | upper-case letters and digits, 4 to 16 | str | - | https://docs.python.org/3/library/stdtypes.html#str |

## External services

| Service | Call | Quota | Cost | On failure |
|---|---|---|---|---|
| n/a | the feature adds no call to an outside service | | | |

## Architecture

| Piece | Layer | Path |
|---|---|---|
| discount rule | service | app/orders/service.py |
| one-coupon limit | service | app/orders/coupons.py |
| order endpoints | api | app/orders/api.py |

## Patterns

| Pattern | Example file | Use for |
|---|---|---|
| service called by a thin endpoint | app/orders/service.py | the discount rule and the coupon limit |

## API contract

| Endpoint | Request | Response | Version | Older clients |
|---|---|---|---|---|
| POST /orders | lines, total | 201 with total and discount | v1 | unchanged: discount is a new field they may ignore |
| POST /orders/{id}/coupons | code | 200, or 409 for a second coupon | v1 | a second coupon was accepted before; now it is refused |

## Data and performance

| Kind | Name | Detail | Index | Budget | Rollback |
|---|---|---|---|---|---|
| migration | add orders.discount | decimal with two places, default 0 | - | - | drop the column |
| query | coupons of an order | where order_id = ? | coupons_order_idx | - | - |
| operation | POST /orders | one insert | - | p95 under 300 ms | - |
| operation | POST /orders/{id}/coupons | one read and one insert | - | p95 under 300 ms | - |

## Security and privacy

| Kind | Subject | Decision | Enforced in |
|---|---|---|---|
| authorisation | POST /orders | a signed-in member, for their own orders | the orders service, from the session |
| authorisation | POST /orders/{id}/coupons | a signed-in member, on their own order | the coupon service, from the session |
| rate limit | POST /orders/{id}/coupons | 10 a minute per member, so codes cannot be guessed | the API middleware |
| validation | total | a total below 0 is refused | the orders service |

## Errors and resilience

| Failure | The user sees | Retry and idempotency |
|---|---|---|
| a second coupon on one order | the order unchanged and the reason | a unique key on the order's coupon makes a repeat safe |
| the order is sent twice | one order | an idempotency key per checkout |

## State and offline

| Screen | States | Kept where | Offline and reconnect |
|---|---|---|---|
| n/a | the feature has no screen; it changes two API operations | | |

## Accessibility and language

| Screen | Labels and focus | Contrast and text size | Strings and locale |
|---|---|---|---|
| n/a | the feature has no screen; it changes two API operations | | |

## Observability

| Signal | Kind | Shows |
|---|---|---|
| order.discount_applied | metric | discounted orders per minute |
| coupon.refused | log | a refused second coupon, with the order id and no personal data |

## Configuration and delivery

| Setting | Per environment | Deploy order |
|---|---|---|
| n/a | the feature adds no setting, secret or flag; the migration runs before the new code | |

## Test strategy

| Level | What it tests | Where |
|---|---|---|
| scenario | the discount and the coupon rules | tests/features/order-discounts.feature |
| unit | the discount rule at 999.99 and 1000.00 | tests/unit/test_discount.py |

## Decisions the diagrams show

- The discount rule is a pure function of the order total, so it needs no seam.
