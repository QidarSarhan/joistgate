# Limits

- Each input file is limited to 4 MiB of raw bytes. Gate 3 allows up to 256 Markdown ADRs and 16 MiB of ADR input in total. A limit violation exits with code 2.
- Gate 3 resolves ADR links within the ADR directory. Stamps hash the same bytes the gate reads. Reports replace destination files atomically, one file at a time. Use a separate output directory for concurrent runs when each run needs its own complete set of records.
- Use input and output directories you control. Path checks and file opens are separate operations, so a process that can rename or replace parent directories during a run can invalidate the path checks.

- Passing means the implemented checks reported no blocking errors. Five of 49 checks are warning-only. Numeric patterns can accept historical targets, unrelated digits, and low availability values. Unlisted vague adjectives can pass. Money checks depend on column names and miss salary, gross and wage in the recorded experiments. (V1, V25)
- SQL checks read PostgreSQL-style DDL without executing it. RLS declarations do not establish effective isolation. FORCE ROW LEVEL SECURITY and connection roles including BYPASSRLS are unchecked. Ledger checks depend on detected table names and declarations. (V22, V25, V31)
- Stamps are unsigned records containing input hashes and check IDs. Effective Gate 4 options are recorded (null ledger_tables means automatic name detection). Non-RLS tenancy and absent ledger/debit-credit tables are recorded as skips. These records do not prove effective isolation or ledger integrity; review warnings and retain the invocation alongside the stamp. (V22–V24)
- C4 validation is structural and does not render Mermaid. It covers Context, Container and Component diagrams. Mandatory relationship technology is a local convention. (V28, E9)
- The MADR-based profile requires Consequences and Pros and Cons beyond MADR 4.0.0 requirements. Quoted accepted status values are rejected in the recorded experiment. ADR cross-references are unchecked. (V27, E6, gap analysis §4)
- Some malformed input types can produce a traceback and exit code 1. Input errors are therefore not uniformly reported as exit code 2. (V26)
- The evidence records 156 tests passing on Python 3.11, 3.12 and 3.13 (an earlier run; the current suite runs 185 tests on Python 3.14, with 184 passing and 1 skipped). The CI matrix includes Python 3.8, Windows and macOS. Python 3.8 reached end of life in 2024. (V4, V5, V50, V51)
- CI checks package layout. To confirm client discovery, follow the vendor guide and run the Quick Start example. Check release attachments on GitHub Releases.
