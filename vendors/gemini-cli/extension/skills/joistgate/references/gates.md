 Gate checks

Severity `error` blocks the gate. `warn` is reported and never blocks. Run `python3 -I scripts/joistgate.py <gate> ... --json` for machine output.

## Gate 1: requirements (`brd.md`)

| ID | Severity | Checks | Fix |
|---|---|---|---|
| G1-01 | error | At least two actors under a heading containing "Actor" or "Stakeholder" | List actors as bullets or table rows |
| G1-02 | error | A permissions table (heading containing "Permission", "RBAC" or "Access control") with 3+ columns and 2+ rows | Role column plus 2+ permission columns |
| G1-03 | error | Both p95 and p99 latency with a number and unit | `p95 < 200 ms`, `p99 < 500 ms` |
| G1-04 | error | Peak throughput as RPS/TPS | `300 RPS at peak` |
| G1-05 | error | Availability as a percentage | `availability 99.9%` |
| G1-06 | error | RPO and RTO each with number and unit | `RPO < 15 min`, `RTO < 1 hour` |
| G1-07 | error | A failure section mentioning timeout/retry, idempotency and degradation/fallback | Add the three behaviors |
| G1-08 | error | Every "As a" story has "I want", "so that" and Given, When, Then | Complete the story |
| G1-09 | error | No vague adjective on a line without a digit (English and Arabic, e.g. fast, secure, سريع, آمن; Arabic-Indic digits count) | Add a number, or mark `<!-- vague-ok -->` |
| G1-10 | error | Tenancy model stated | Row-level security, schema/database per tenant, or single-tenant |
| G1-11 | error | Hosting or regulatory constraints stated | State region and laws, or that none apply |
| G1-12 | warn | Segregation of duties mentioned when payments, refunds or ledger are in scope | Add a maker-checker rule |

Not checked: whether the numbers are realistic, whether stories are complete, whether the actors are the right ones.

## Gate 2: domain model (`contexts.json`)

| ID | Severity | Checks | Fix |
|---|---|---|---|
| G2-01 | error | Unique context names, valid classification, at least one core | `core`, `supporting` or `generic` |
| G2-02 | error | Each aggregate root in exactly one context, every context has one | Keep one owner; translate elsewhere through an ACL |
| G2-03 | error | Each table owned by exactly one context | Split or move the table |
| G2-04 | error | Relationship ends exist; mechanism is `event`, `rest`, `grpc` or `queue` | No shared database or cross-context join |
| G2-05 | error | `event` relationships set `outbox: true` | Publish from the same transaction |
| G2-06 | error | External systems have `acl: true`, one `integrated_by` context, and use pattern `acl` | Put an anti-corruption layer in front |
| G2-07 | error | Pattern is valid; `shared-kernel` has a justification | Write the justification or change the pattern |
| G2-08 | error / warn | Ledger tables owned only by the ledger context; inbound relationships are signed events. Warns when no ledger context exists | Use `mechanism: event` and `signed: true` |
| G2-09 | error / warn | Glossary entries are per context with real definitions. Warns when an aggregate root has no entry | `{"Term": {"Context": "definition"}}` |
| G2-10 | warn | No dependency cycles between contexts | Break with an event or a partnership |

Not checked: whether the boundaries are the right ones, or whether the core domain is really the differentiator.

## Gate 3: decisions and diagrams (`adr/*.md`, `c4.md`)

| ID | Severity | Checks | Fix |
|---|---|---|---|
| G3-01 | error | Each ADR has a title, `Status:`, a valid `Date:`, and the JoistGate MADR-based sections (context, options, outcome, consequences, pros and cons) | Fill the missing part |
| G3-02 | error | At least two considered options | Add a real alternative |
| G3-03 | error | Negative consequences or "Bad, because" stated | State the trade-off |
| G3-04 | error | No template placeholders left | Replace `[short title...]`, `[Option 1]` etc. |
| G3-05 | warn | ADR titles cover database, tenancy, authentication, messaging | Add the missing ADR |
| G3-06 | error | C4 level 1, 2 and 3 diagrams present | Add `C4Context`, `C4Container`, `C4Component` blocks |
| G3-07 | error | Structurally valid C4 Mermaid: first line, balanced quotes, parentheses and braces, unique ids, declared relationship endpoints, no unknown lines | Fix the syntax |
| G3-08 | error | Every relationship has a protocol/technology (4th argument) | `Rel(a, b, "Calls", "JSON / HTTPS")` |
| G3-09 | error | Every container and component has a technology (3rd argument) | `Container(id, "Name", "Laravel 11", "desc")` |
| G3-10 | error | Stateful containers (databases, queues, caches) describe replica/failover/cluster, or carry a waiver | Describe it, or add `%% spof-accepted: id - reason` |
| G3-11 | error | A dead-letter queue is mentioned when queues or workers exist | Say where failed messages go |
| G3-12 | warn | Every declared element has a relationship | Connect or remove it |

Not checked: that the diagram renders in Mermaid (run `mmdc`), that the decisions are right, that stateless containers are redundant.

## Gate 4: data and plan (`schema.sql`, `erd.md`, `backlog.json`)

| ID | Severity | Checks | Fix |
|---|---|---|---|
| G4-01 | error | No FLOAT, REAL, DOUBLE or MONEY on amount-like columns | `NUMERIC(18,4)` or integer minor units |
| G4-02 | error / warn | Amounts are NUMERIC/DECIMAL with scale 2+. Warns for integer amounts not named `*_minor` | Add precision and scale, or rename |
| G4-03 | error / warn | Every tenant table has `tenant_id` NOT NULL, an index starting with it, row-level security enabled and a policy. Warns and skips for schema/database tenancy | Use `--shared-tables` for global tables |
| G4-04 | error / warn | Ledger tables are append-only (REVOKE, or a BEFORE UPDATE/DELETE trigger whose function raises) and use no cascading foreign keys. Warns when no ledger table is found | Add the trigger and `ON DELETE RESTRICT` |
| G4-05 | error | A DEFERRABLE constraint trigger on the lines table runs a function that sums debit and credit | Add the deferred balance check |
| G4-06 | error | Text `status`/`state` columns have CHECK or an enum type | `CHECK (status IN (...))` |
| G4-07 | error | Ledger tables have `created_at`, `created_by`, `idempotency_key`, `content_hash` | Add the columns |
| G4-08 | error | Every table has a primary key | Add one |
| G4-09 | error | snake_case table and column names (quoted mixed case counts as a violation) | Rename |
| G4-10 | error | Foreign keys point to existing tables created earlier in the file | Reorder or fix the reference |
| G4-11 | error / warn | ERD is valid `erDiagram` syntax and entities match SQL tables. Warns for tables missing from the ERD | Add or remove entities |
| G4-12 | warn | Foreign key columns lead some index | Add an index |
| G4-13 | error | Backlog ids are unique, dependencies exist, no cycles | Fix the graph |
| G4-14 | error | `layer` is valid and no task depends on a later layer (migration, repository, service, api, ui, test) | Reorder dependencies |
| G4-15 | error | At least one `test` task | Define integration/end-to-end tests first |

Defaults: ledger tables are those named `journal_*` or `ledger_*` (override with `--ledger-tables a,b`); the tenant column is `tenant_id` (`--tenant-column`).

Not checked: that the SQL executes on your database, that the policies are correct, that indexes match real query patterns. The parser reads PostgreSQL-style DDL; MySQL-specific syntax is not covered.

## Interpretation limits

Five checks are warning-only (G1-12, G2-10, G3-05, G3-12, G4-12). Six have mixed severity (G2-08, G2-09, G4-02, G4-03, G4-04, G4-11). Numeric matching can accept unrelated digits and historical targets. See `limits.md` for observed bypasses and stamp limitations.
