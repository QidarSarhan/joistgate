# Use PostgreSQL as the primary database

- Status: accepted
- Deciders: platform team
- Date: 2026-11-13

## Context and Problem Statement

BookNook stores orders, listings and an append-only ledger for many shops in one database. We need transactions, row-level security and deferred constraints.

## Decision Drivers

- Row-level security for tenant isolation
- Deferred constraint triggers to keep ledger entries balanced
- Team experience and managed hosting availability

## Considered Options

- PostgreSQL 16
- MySQL 8
- MongoDB 7

## Decision Outcome

Chosen option: "PostgreSQL 16", because it is the only option that offers row-level security and deferred constraint triggers natively.

### Positive Consequences

- Isolation and ledger balance are enforced by the database, not only by application code.

### Negative Consequences

- Vertical scaling limits for writes; later growth needs read replicas or partitioning.
- Team must maintain trigger and policy migrations carefully.

## Pros and Cons of the Options

### PostgreSQL 16

- Good, because it has row-level security and deferred constraint triggers.
- Bad, because horizontal write scaling needs extra work.

### MySQL 8

- Good, because it is widely known.
- Bad, because it has no native row-level security.

### MongoDB 7

- Good, because schemas are flexible.
- Bad, because multi-document ledger invariants are harder to guarantee.
