# Isolate tenants with row-level security in a shared database

- Status: accepted
- Deciders: platform team
- Date: 2026-11-13

## Context and Problem Statement

Shops must never see each other's data. A missed filter in application code must not leak rows.

## Decision Drivers

- Zero tolerance for cross-tenant reads
- Low operational cost for hundreds of small shops

## Considered Options

- Shared database with tenant_id and row-level security
- Schema per tenant
- Database per tenant

## Decision Outcome

Chosen option: "Shared database with tenant_id and row-level security", because it keeps operations simple while the database still refuses cross-tenant reads.

### Positive Consequences

- One migration path for every shop.
- Isolation holds even if application scoping is forgotten.

### Negative Consequences

- A noisy tenant can affect others; per-tenant quotas are needed.
- Every table and index must lead with tenant_id.

## Pros and Cons of the Options

### Shared database with tenant_id and row-level security

- Good, because one schema serves all shops.
- Bad, because noisy neighbours share resources.

### Schema per tenant

- Good, because isolation is structural.
- Bad, because migrations run once per shop.

### Database per tenant

- Good, because blast radius is smallest.
- Bad, because cost and operations grow linearly with shops.
