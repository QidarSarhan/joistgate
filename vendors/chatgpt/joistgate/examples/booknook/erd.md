# BookNook ERD

```mermaid
erDiagram
  tenants ||--o{ accounts : has
  tenants ||--o{ outbox_events : emits
  tenants ||--o{ journal_entries : owns
  accounts ||--o{ listings : sells
  accounts ||--o{ orders : places
  orders ||--|{ order_lines : contains
  listings ||--o{ order_lines : sold_as
  orders ||--o{ payments : paid_by
  journal_entries ||--|{ journal_entry_lines : balances
  journal_entry_lines {
    uuid id PK
    uuid tenant_id FK
    uuid entry_id FK
    numeric debit
    numeric credit
  }
```
