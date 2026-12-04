# Artifact formats

All formats are plain text so any agent can write them. `examples/booknook/` shows each one filled in.

## brd.md (Gate 1)

Markdown with these headings (matching is by keyword, case-insensitive):

- `## Actors`: bullets or table rows, two or more.
- `## Permissions (RBAC matrix)`: a table, first column the role, then permission columns.
- Non-functional numbers anywhere in the file: `p95 < 200 ms`, `p99 < 500 ms`, `300 RPS`, `availability 99.9%`, `RPO < 15 min`, `RTO < 1 hour`.
- `## Tenancy` and `## Data hosting and regulation`.
- `## Failure modes and degradation`: timeouts and retries, idempotency, what keeps working.
- User stories, each starting `As a ..., I want ..., so that ...` followed by Given, When, Then lines before the next story or heading.

## contexts.json (Gate 2)

```json
{
  "glossary": {"Order": {"Orders": "A buyer's request to purchase listings."}},
  "contexts": [
    {"name": "Orders", "classification": "core",
     "aggregate_roots": ["Order"], "tables": ["orders", "order_lines"]}
  ],
  "external_systems": [{"name": "FablePay", "integrated_by": "Payments", "acl": true}],
  "relationships": [
    {"upstream": "Orders", "downstream": "Payments", "pattern": "customer-supplier",
     "mechanism": "event", "outbox": true}
  ]
}
```

- `classification`: `core`, `supporting`, `generic`.
- `pattern`: `acl`, `shared-kernel` (needs `justification`), `customer-supplier`, `ohs`, `published-language`, `conformist`, `partnership`.
- `mechanism`: `event`, `rest`, `grpc`, `queue`. Event relationships need `outbox: true`. Relationships into the ledger context need `signed: true`.
- The ledger context is the one whose name contains "ledger" or "accounting".

## adr/*.md (Gate 3)

One file per decision in the JoistGate MADR-based layout. Consequences and Pros and Cons are local requirements beyond MADR 4.0.0. Use unquoted status values because quoted accepted values are rejected. Blank template: `assets/adr-template.md`. Required: a `# Title`, `Status:` (`proposed`, `accepted`, `rejected`, `deprecated`, `superseded by ...`), `Date: YYYY-MM-DD`, then the sections Context and Problem Statement, Considered Options (2+ bullets), Decision Outcome, a Consequences section that states negatives, and Pros and Cons of the Options.

## c4.md (Gate 3)

Three fenced `mermaid` blocks: `C4Context`, `C4Container`, `C4Component`. Local conventions the linter enforces. Mermaid makes relationship technology optional. JoistGate checks the three diagram types below. Dynamic and Deployment diagrams are outside its coverage.

- `Container(id, "Name", "Technology", "Description")`: technology is mandatory.
- `Rel(from, to, "Label", "Protocol")`: protocol is mandatory.
- Databases and queues use `ContainerDb` / `ContainerQueue`. Their description must mention replica, failover, cluster or similar.
- Accepted risk: a Mermaid comment `%% spof-accepted: <id> - <reason>`.
- Mention the dead-letter queue somewhere in the file or an ADR when queues or workers exist.

## schema.sql (Gate 4)

PostgreSQL-style DDL, tables in dependency order. Per tenant table: `tenant_id UUID NOT NULL`, an index starting with `tenant_id`, `ALTER TABLE ... ENABLE ROW LEVEL SECURITY`, and a `CREATE POLICY`. Ledger tables (`journal_*`, `ledger_*`): append-only trigger or REVOKE, `ON DELETE RESTRICT`, audit columns, and a deferred balance trigger on the lines table (columns containing `debit` and `credit`).

## erd.md (Gate 4)

A fenced `mermaid` block starting `erDiagram`, with relationship lines such as `tenants ||--o{ accounts : has` and optional entity blocks. Entity names must match table names.

## backlog.json (Gate 4)

```json
{"tasks": [
  {"id": "T1", "title": "Migrations", "layer": "migration", "depends_on": []},
  {"id": "T2", "title": "Order repository", "layer": "repository", "depends_on": ["T1"]}
]}
```

Layers in order: `migration`, `repository`, `service`, `api`, `ui`, `test`. `python3 -I scripts/joistgate.py order --backlog backlog.json` prints a valid execution order.

## joistgate.json (runner config)

Paths are relative to the config file: `brd`, `contexts`, `adr_dir`, `c4`, `sql`, `erd`, `backlog`; optional `ledger_tables`, `shared_tables` (lists), `tenancy` (`rls`, `schema`, `database`), `tenant_column`.
