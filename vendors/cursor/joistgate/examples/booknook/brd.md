# BookNook: Business Requirements

BookNook is a fictional marketplace where independent shops sell used books. This file is a worked example for JoistGate Gate 1.

## Actors

- Platform admin: onboards shops and handles disputes.
- Shop owner: runs one tenant (a shop), manages staff and payouts.
- Seller: lists books for a shop.
- Buyer: browses, orders and pays.
- Accountant: reviews the ledger and approves refunds.

## Permissions (RBAC matrix)

| Role | List books | Place orders | Approve refunds | View ledger |
|---|---|---|---|---|
| Platform admin | no | no | no | yes |
| Shop owner | yes | no | yes | yes |
| Seller | yes | no | no | no |
| Buyer | no | yes | no | no |
| Accountant | no | no | yes | yes |

Segregation of duties: the person who requests a refund cannot approve it (maker-checker, four-eyes).

## Non-functional requirements

- Latency: p95 < 200 ms and p99 < 500 ms for read endpoints; p95 < 400 ms for checkout.
- Throughput: 300 RPS at peak.
- Availability: 99.9% monthly for checkout and order status.
- Recovery: RPO < 15 min, RTO < 1 hour.

## Tenancy

One shared database. Every tenant row carries `tenant_id`, and row-level security enforces tenant isolation as a second layer behind application scoping.

## Data hosting and regulation

Data is hosted in a single region chosen at onboarding. Personal data follows the shop's local data-protection law. No tax-authority integration is in scope for this release.

## Failure modes and degradation

- Payment gateway timeout: the callback endpoint answers within 2 s; the gateway retries for 24 h and the system accepts every retry safely.
- Idempotency: every payment callback is applied once per (transaction id, state); repeated deliveries return 200 and change nothing.
- Degradation: if search is down, browsing by category keeps working; if the queue is down, orders are accepted and events are stored in the outbox until it recovers.
- Out-of-order callbacks never move an order backwards.

## User stories

### Story 1: Seller lists a book

As a seller, I want to list a used book, so that buyers can find it.

- Given I am signed in as a seller of a shop
- When I submit a listing with title, price and condition
- Then the listing is saved and appears in search within 5 seconds

### Story 2: Buyer pays for an order

As a buyer, I want to pay by card, so that the shop ships my books.

- Given I have an order in state pending
- When the payment gateway confirms my payment
- Then the order becomes paid exactly once, even if the confirmation arrives 3 times

### Story 3: Accountant approves a refund

As an accountant, I want to approve a refund requested by someone else, so that no one approves their own request.

- Given a refund was requested by a shop owner
- When I approve it
- Then a reversing ledger entry is appended and the original entry stays unchanged
