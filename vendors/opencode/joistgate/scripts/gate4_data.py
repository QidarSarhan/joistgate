"""Gate 4: relational schema, tenant isolation, ledger integrity, ERD and backlog.

Parses PostgreSQL-style DDL with a small tolerant parser (CREATE TABLE / TYPE /
INDEX / TRIGGER / FUNCTION / POLICY, ALTER ... ROW LEVEL SECURITY, REVOKE).
It reads DDL text only; it never connects to a database.
"""
import json
import re

from common import Report, read_text, read_json, split_args, ArchError

GATE = "GATE_4_ERD"

CHECKS = {
    "G4-01": "No floating-point or MONEY column holds an amount",
    "G4-02": "Amount columns are NUMERIC/DECIMAL with scale 2+, or integer minor units",
    "G4-03": "Tenant tables carry tenant_id (NOT NULL), a leading index, and row-level security",
    "G4-04": "Ledger tables are append-only and never cascade-delete",
    "G4-05": "A deferred constraint trigger enforces debits = credits per entry",
    "G4-06": "Status/state columns are constrained by an enum or CHECK",
    "G4-07": "Ledger tables carry created_at, created_by, idempotency_key, content_hash",
    "G4-08": "Every table has a primary key",
    "G4-09": "Table and column names are snake_case",
    "G4-10": "Foreign keys reference tables created earlier in the file",
    "G4-11": "The Mermaid ERD matches the SQL tables",
    "G4-12": "Foreign key columns are covered by an index",
    "G4-13": "Backlog tasks have unique ids, existing dependencies and no cycles",
    "G4-14": "Backlog dependencies follow the vertical-slice layer order",
    "G4-15": "The backlog contains integration or end-to-end test tasks",
}

FLOAT_TYPES = ("FLOAT", "REAL", "DOUBLE", "MONEY")
MONEY_NAME = re.compile(r"(amount|price|total|balance|debit|credit|fee|cost|tax|vat|subtotal|discount|commission|payout|refund)", re.I)
MONEY_EXCLUDE = re.compile(r"(_id|_at|_count|_items|_qty|_quantity|_type|_status|_code|_rate|_pct|_percent)$", re.I)
MINOR_SUFFIX = re.compile(r"(_minor|_cents|_fils|_piasters|_halalas)$", re.I)
SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")
STATUS_NAME = re.compile(r"^(status|state)$|(_status|_state)$", re.I)
TEXT_TYPES = ("TEXT", "VARCHAR", "CHAR", "CHARACTER", "CITEXT")
LAYERS = ["migration", "repository", "service", "api", "ui", "test"]
LEDGER_AUDIT = ("created_at", "created_by", "idempotency_key", "content_hash")


# ---------------------------------------------------------------- SQL parsing

_QUOTED = re.compile(r"""(?i:E'(?:\\.|''|[^'\\])*')|'(?:''|[^'])*'|"(?:""|[^"])*"|(\$(?:[a-zA-Z_]\w*)?\$)""", re.S)


def _quoted_end(sql, start):
    match = _QUOTED.match(sql, start)
    if not match:
        return start
    tag = match.group(1)
    if tag is None:
        return match.end()
    end = sql.find(tag, match.end())
    return len(sql) if end < 0 else end + len(tag)


def _strip_comments(sql):
    out, i = [], 0
    while i < len(sql):
        end = _quoted_end(sql, i)
        if end > i:
            out.append(sql[i:end])
            i = end
        elif sql.startswith("--", i):
            end = sql.find("\n", i)
            i = len(sql) if end < 0 else end
        elif sql.startswith("/*", i):
            depth = 1
            i += 2
            while depth and i < len(sql):
                if sql.startswith("/*", i):
                    depth += 1
                    i += 2
                elif sql.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            out.append(" ")
        else:
            out.append(sql[i])
            i += 1
    return "".join(out)


def _split_statements(sql):
    statements, start, i = [], 0, 0
    while i < len(sql):
        end = _quoted_end(sql, i)
        if end > i:
            i = end
            continue
        if sql[i] == ";":
            statements.append(sql[start:i].strip())
            start = i + 1
        i += 1
    statements.append(sql[start:].strip())
    return [stmt for stmt in statements if stmt]

def _name(raw):
    return raw.strip().strip('"').split(".")[-1].strip('"').lower()


def _top_level_split(body):
    parts, cur, depth, inq = [], [], 0, False
    for ch in body:
        if ch == "'":
            inq = not inq
        if not inq:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


COL = re.compile(
    r"^\"?(\w+)\"?\s+(.+?)(?=\s+(?:NOT\s+NULL|NULL|DEFAULT|PRIMARY\s+KEY|REFERENCES|CHECK|UNIQUE|GENERATED|CONSTRAINT|COLLATE)\b|$)(.*)$",
    re.I | re.S,
)
ON_DELETE = re.compile(r"ON\s+DELETE\s+(CASCADE|SET\s+NULL|SET\s+DEFAULT|RESTRICT|NO\s+ACTION)", re.I)


def _parse_table(name, body):
    t = {"name": name, "raw": name, "columns": {}, "order": [], "pk": [], "fks": [], "checks": [], "uniques": []}
    for item in _top_level_split(body):
        up = item.upper()
        if re.match(r'^(CONSTRAINT\s+(?:"[^"]+"|\S+)\s+)?PRIMARY\s+KEY', up):
            m = re.search(r"\(([^)]*)\)", item)
            if m:
                t["pk"] = [c.strip().strip('"').lower() for c in m.group(1).split(",")]
        elif re.match(r'^(CONSTRAINT\s+(?:"[^"]+"|\S+)\s+)?FOREIGN\s+KEY', up):
            m = re.search(r"FOREIGN\s+KEY\s*\(([^)]*)\)\s*REFERENCES\s+([\w.\"]+)", item, re.I)
            if m:
                od = ON_DELETE.search(item)
                t["fks"].append({"cols": [c.strip().strip('"').lower() for c in m.group(1).split(",")],
                                 "ref": _name(m.group(2)), "on_delete": re.sub(r"\s+", " ", od.group(1).upper()) if od else "NO ACTION"})
        elif re.match(r'^(CONSTRAINT\s+(?:"[^"]+"|\S+)\s+)?UNIQUE', up):
            m = re.search(r"\(([^)]*)\)", item)
            if m:
                t["uniques"].append([c.strip().strip('"').lower() for c in m.group(1).split(",")])
        elif re.match(r'^(CONSTRAINT\s+(?:"[^"]+"|\S+)\s+)?CHECK', up):
            t["checks"].append(item)
        elif re.match(r"^(EXCLUDE|LIKE)\b", up):
            continue
        else:
            m = COL.match(item)
            if not m:
                continue
            cname, ctype, rest = m.group(1).lower(), re.sub(r"\s+", " ", m.group(2).strip()).upper(), m.group(3)
            col = {"raw": m.group(1), "type": ctype, "not_null": bool(re.search(r"NOT\s+NULL|PRIMARY\s+KEY", rest, re.I)), "checks": []}
            if re.search(r"PRIMARY\s+KEY", rest, re.I):
                t["pk"] = [cname]
            ref = re.search(r"REFERENCES\s+([\w.\"]+)", rest, re.I)
            if ref:
                od = ON_DELETE.search(rest)
                t["fks"].append({"cols": [cname], "ref": _name(ref.group(1)),
                                 "on_delete": re.sub(r"\s+", " ", od.group(1).upper()) if od else "NO ACTION"})
            if re.search(r"\bUNIQUE\b", rest, re.I):
                t["uniques"].append([cname])
            for c in re.findall(r"CHECK\s*\((.*)\)", rest, re.I | re.S):
                col["checks"].append(c)
            t["columns"][cname] = col
            t["order"].append(cname)
    return t


def parse_sql(sql):
    model = {"tables": {}, "table_order": [], "enums": {}, "indexes": {}, "rls": set(), "policies": {},
             "triggers": [], "functions": {}, "revokes": []}
    for stmt in _split_statements(_strip_comments(sql)):
        s = re.sub(r"\s+", " ", stmt) if not stmt.upper().lstrip().startswith(("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION")) else stmt
        up = s.upper()
        m = re.match(r"CREATE\s+(?:UNLOGGED\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"]+)\s*\((.*)\)\s*(?:PARTITION\s+BY.*)?$", stmt, re.I | re.S)
        if m:
            name = _name(m.group(1))
            model["tables"][name] = _parse_table(name, m.group(2))
            model["tables"][name]["raw"] = m.group(1).strip().split(".")[-1].strip('"')
            model["table_order"].append(name)
            continue
        m = re.match(r"ALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?([\w.\"]+)\s+(.+)", stmt, re.I | re.S)
        if m and _name(m.group(1)) in model["tables"]:
            name = _name(m.group(1))
            table = model["tables"][name]
            for action in _top_level_split(m.group(2)):
                key = re.match(r'ADD\s+((?:CONSTRAINT\s+(?:"(?:[^"]|"")+"|\S+)\s+)?(?:PRIMARY|FOREIGN)\s+KEY\b.*)', action, re.I | re.S)
                if not key:
                    continue
                keys = _parse_table(name, key.group(1))
                if keys["pk"]:
                    table["pk"] = keys["pk"]
                    for col in table["pk"]:
                        if col in table["columns"]:
                            table["columns"][col]["not_null"] = True
                for fk in keys["fks"]:
                    fk["ref_created"] = fk["ref"] in model["tables"]
                    table["fks"].append(fk)
        m = re.match(r"CREATE\s+TYPE\s+([\w.\"]+)\s+AS\s+ENUM", stmt, re.I)
        if m:
            model["enums"][_name(m.group(1))] = True
            continue
        m = re.match(r"CREATE\s+(UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?\S+\s+ON\s+(?:ONLY\s+)?([\w.\"]+)\s*(?:USING\s+\w+\s*)?\((.*)\)", stmt, re.I | re.S)
        if m:
            cols = [re.split(r"[\s(]", c.strip().strip('"').lower())[0] for c in split_args(m.group(3))]
            model["indexes"].setdefault(_name(m.group(2)), []).append(cols)
            continue
        m = re.match(r"ALTER\s+TABLE\s+(?:ONLY\s+)?([\w.\"]+)\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY", stmt, re.I)
        if m:
            model["rls"].add(_name(m.group(1)))
            continue
        m = re.match(r"CREATE\s+POLICY\s+(?:\"[^\"]+\"|\S+)\s+ON\s+([\w.\"]+)", stmt, re.I)
        if m:
            model["policies"][_name(m.group(1))] = model["policies"].get(_name(m.group(1)), 0) + 1
            continue
        m = re.match(r"CREATE\s+(CONSTRAINT\s+)?TRIGGER\s+\S+\s+(BEFORE|AFTER|INSTEAD\s+OF)\s+(.+?)\s+ON\s+([\w.\"]+)(.*)", stmt, re.I | re.S)
        if m:
            fn = re.search(r"EXECUTE\s+(?:FUNCTION|PROCEDURE)\s+([\w.\"]+)", m.group(5), re.I)
            model["triggers"].append({
                "constraint": bool(m.group(1)), "timing": re.sub(r"\s+", " ", m.group(2).upper()),
                "events": set(re.findall(r"UPDATE|DELETE|INSERT|TRUNCATE", m.group(3).upper())),
                "table": _name(m.group(4)), "deferrable": "DEFERRABLE" in m.group(5).upper(),
                "function": _name(fn.group(1)) if fn else None})
            continue
        m = re.match(r"CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+([\w.\"]+)\s*\(.*?\$(\w*)\$(.*?)\$\2\$", stmt, re.I | re.S)
        if m:
            model["functions"][_name(m.group(1))] = m.group(3)
            continue
        if up.startswith("REVOKE"):
            model["revokes"].append(s)
    return model


# ------------------------------------------------------------------- checks

def _is_ledger(name, ledger_tables):
    if ledger_tables is not None:
        return name in ledger_tables
    return bool(re.match(r"^(journal|ledger)", name))


def _check_sql(rep, path, model, ledger_tables, shared_tables, tenancy, tenant_col):
    tables = model["tables"]
    if not tables:
        rep.error("G4-08", path, "No CREATE TABLE statements were found.")
        return
    ledger = [t for t in tables if _is_ledger(t, ledger_tables)]

    for tname, t in tables.items():
        if not SNAKE.match(t["raw"]):
            rep.error("G4-09", t["raw"], "Table name must be snake_case.")
        for cname, col in t["columns"].items():
            if not SNAKE.match(col["raw"]):
                rep.error("G4-09", "%s.%s" % (tname, col["raw"]), "Column name must be snake_case.")
        if not t["pk"]:
            rep.error("G4-08", tname, "Add a PRIMARY KEY.")

        for cname, col in t["columns"].items():
            where = "%s.%s" % (tname, cname)
            ctype = col["type"]
            if MONEY_NAME.search(cname) and not MONEY_EXCLUDE.search(cname):
                if ctype.startswith(FLOAT_TYPES):
                    rep.error("G4-01", where, "Money must not use %s. Use NUMERIC(18,4) or integer minor units." % ctype)
                else:
                    m = re.match(r"(NUMERIC|DECIMAL)(?:\((\d+)(?:,\s*(\d+))?\))?$", ctype)
                    if m:
                        if not m.group(2) or int(m.group(3) or 0) < 2:
                            rep.error("G4-02", where, "Use NUMERIC(p,s) with scale 2 or more (e.g. NUMERIC(18,4)); got %s." % ctype)
                    elif ctype.startswith(TEXT_TYPES + ("JSON", "JSONB")):
                        rep.error("G4-02", where, "Amount stored as %s. Use NUMERIC(p,s) with scale 2 or more, or integer minor units." % ctype)
                    elif re.match(r"(BIGINT|INTEGER|INT|SMALLINT|INT8|INT4)$", ctype):
                        if not MINOR_SUFFIX.search(cname):
                            rep.warn("G4-02", where, "Integer amount: name it *_minor (minor currency units) so the scale is explicit.")
            if STATUS_NAME.search(cname) and ctype.startswith(TEXT_TYPES):
                constrained = bool(col["checks"]) or any(re.search(r"\b%s\b" % cname, c, re.I) for c in t["checks"])
                if not constrained:
                    rep.error("G4-06", where, "Constrain with CHECK (%s IN (...)) or a CREATE TYPE ... AS ENUM." % cname)

        # FK ordering
        for fk in t["fks"]:
            ref = fk["ref"]
            if ref != tname and ref in tables:
                if not fk.get("ref_created", model["table_order"].index(ref) <= model["table_order"].index(tname)):
                    rep.error("G4-10", tname, "References %s, which is created later in the file. Reorder the migrations." % ref)
            elif ref not in tables:
                rep.error("G4-10", tname, "References unknown table %s." % ref)

        # FK coverage
        leading = [i[0] for i in model["indexes"].get(tname, []) if i] + t["pk"][:1] + [u[0] for u in t["uniques"] if u]
        for fk in t["fks"]:
            if fk["cols"] and fk["cols"][0] not in leading:
                rep.warn("G4-12", "%s.%s" % (tname, fk["cols"][0]), "Foreign key column has no index starting with it.")

    # G4-03 tenancy
    if tenancy == "rls":
        exempt = set(shared_tables) | {"tenants"}
        for tname, t in tables.items():
            if tname in exempt:
                continue
            col = t["columns"].get(tenant_col)
            if col is None:
                rep.error("G4-03", tname, "Add %s (NOT NULL) or list the table in --shared-tables." % tenant_col)
                continue
            if not col["not_null"]:
                rep.error("G4-03", tname, "%s must be NOT NULL." % tenant_col)
            leads = [i[0] for i in model["indexes"].get(tname, []) if i] + [u[0] for u in t["uniques"] if u] + t["pk"][:1]
            if tenant_col not in leads:
                rep.error("G4-03", tname, "Add an index whose first column is %s." % tenant_col)
            if tname not in model["rls"] or not model["policies"].get(tname):
                rep.error("G4-03", tname, "Enable row-level security and add a policy (ALTER TABLE ... ENABLE ROW LEVEL SECURITY; CREATE POLICY ...).")
    else:
        rep.skip("G4-03", "tenancy '%s': tenant_id and RLS checks require row tenancy" % tenancy)
        rep.warn("G4-03", path, "Tenancy '%s': tenant_id/RLS checks skipped; isolation must be proven at schema/database level." % tenancy)

    # G4-04 / G4-05 / G4-07 ledger
    if not ledger:
        for cid in ("G4-04", "G4-05", "G4-07"):
            rep.skip(cid, "no ledger tables detected")
        rep.warn("G4-04", path, "No ledger tables detected (names starting journal_/ledger_, or --ledger-tables). Ignore if there is no accounting.")
    for lt in ledger:
        t = tables[lt]
        before_events = set()
        raising = False
        for tr in model["triggers"]:
            if tr["table"] == lt and tr["timing"] == "BEFORE":
                before_events |= tr["events"]
                if tr["function"] and re.search(r"RAISE\s+EXCEPTION", model["functions"].get(tr["function"], ""), re.I):
                    raising = True
        revoked = any(re.search(r"\bUPDATE\b", r, re.I) and re.search(r"\bDELETE\b", r, re.I) and re.search(r"\b%s\b" % re.escape(lt), r, re.I) for r in model["revokes"])
        if not (revoked or ({"UPDATE", "DELETE"} <= before_events and raising)):
            rep.error("G4-04", lt, "Make it append-only: REVOKE UPDATE, DELETE, or a BEFORE UPDATE OR DELETE trigger whose function does RAISE EXCEPTION.")
        for fk in t["fks"]:
            if fk["on_delete"] in ("CASCADE", "SET NULL", "SET DEFAULT"):
                rep.error("G4-04", lt, "Foreign key to %s uses ON DELETE %s; ledger keys must be RESTRICT/NO ACTION." % (fk["ref"], fk["on_delete"]))
        for need in LEDGER_AUDIT:
            if need not in t["columns"]:
                rep.error("G4-07", lt, "Ledger table needs a %s column." % need)
    lines_tables = [lt for lt in ledger if "debit" in "".join(tables[lt]["columns"]) and "credit" in "".join(tables[lt]["columns"])]
    if ledger and not lines_tables:
        rep.skip("G4-05", "no ledger tables with debit and credit columns detected")
    for lt in lines_tables:
        ok = False
        for tr in model["triggers"]:
            if tr["table"] == lt and tr["constraint"] and tr["deferrable"]:
                body = model["functions"].get(tr["function"] or "", "")
                if re.search(r"SUM\s*\(", body, re.I) and "debit" in body.lower() and "credit" in body.lower():
                    ok = True
        if not ok:
            rep.error("G4-05", lt, "Add CREATE CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED whose function compares SUM(debit) with SUM(credit) per entry.")


def _check_erd(rep, erd_path, model):
    text = read_text(erd_path)
    rep.add_input(erd_path)
    blocks = re.findall(r"```mermaid\s*\n(.*?)```", text, re.S)
    blocks = [b for b in blocks if b.strip().startswith("erDiagram")]
    if not blocks:
        rep.error("G4-11", erd_path, "No ```mermaid erDiagram block found.")
        return
    rel = re.compile(r"^([A-Za-z_]\w*)\s+(\|\||\|o|\}\||\}o)(--|\.\.)(\|\||o\||\|\{|o\{)\s+([A-Za-z_]\w*)\s*:\s*(\S.*)$")
    ent_open = re.compile(r"^([A-Za-z_]\w*)\s*\{$")
    attr = re.compile(r'^[A-Za-z][\w\-()\[\]]*\s+\w+(\s+(PK|FK|UK)(\s*,\s*(PK|FK|UK))*)?(\s+".*")?$')
    entities = set()
    for b in blocks:
        inside = False
        for n, raw in enumerate(b.splitlines()[1:], 2):
            line = raw.strip()
            if not line or line.startswith("%%") or line.startswith("title"):
                continue
            if inside:
                if line == "}":
                    inside = False
                elif not attr.match(line):
                    rep.error("G4-11", "line %d" % n, "Unrecognized attribute line: %s" % line[:60])
                continue
            m = ent_open.match(line)
            if m:
                entities.add(m.group(1).lower())
                inside = True
                continue
            m = rel.match(line)
            if m:
                entities.update((m.group(1).lower(), m.group(5).lower()))
                continue
            rep.error("G4-11", "line %d" % n, "Invalid erDiagram syntax: %s" % line[:60])
        if inside:
            rep.error("G4-11", erd_path, "Unclosed entity block.")
    tables = set(model["tables"])
    for e in sorted(entities - tables):
        rep.error("G4-11", e, "ERD entity has no matching SQL table.")
    for t in sorted(tables - entities):
        rep.warn("G4-11", t, "SQL table is missing from the ERD.")


def _task_dependencies(task):
    deps = task.get("depends_on", [])
    if not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps):
        raise ArchError("task %s: depends_on must be a list of strings" % task.get("id"))
    return deps


def _check_backlog(rep, path):
    data = read_json(path)
    rep.add_input(path)
    tasks = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(tasks, list) or not tasks:
        rep.error("G4-13", path, "Backlog must be {\"tasks\": [...]} with at least one task.")
        return
    ids, byid = [], {}
    for t in tasks:
        if not isinstance(t, dict) or not t.get("id"):
            rep.error("G4-13", path, "Every task needs an 'id'.")
            continue
        ids.append(t["id"])
        byid[t["id"]] = t
    for i in set(ids):
        if ids.count(i) > 1:
            rep.error("G4-13", i, "Duplicate task id.")
    for t in byid.values():
        for d in _task_dependencies(t):
            if d not in byid:
                rep.error("G4-13", t["id"], "Depends on unknown task '%s'." % d)
        if t.get("layer") not in LAYERS:
            rep.error("G4-14", t["id"], "layer must be one of: %s." % ", ".join(LAYERS))
        else:
            for d in _task_dependencies(t):
                dep = byid.get(d)
                if dep and dep.get("layer") in LAYERS and LAYERS.index(dep["layer"]) > LAYERS.index(t["layer"]):
                    rep.error("G4-14", t["id"], "Task in layer '%s' depends on later layer '%s' (%s)." % (t["layer"], dep["layer"], d))
    state = {}

    def visit(n, stack):
        state[n] = 1
        for d in _task_dependencies(byid[n]):
            if d not in byid:
                continue
            if state.get(d) == 1:
                rep.error("G4-13", " -> ".join(stack + [n, d]), "Dependency cycle.")
            elif state.get(d) is None:
                visit(d, stack + [n])
        state[n] = 2

    for n in byid:
        if state.get(n) is None:
            visit(n, [])
    if not any(t.get("layer") == "test" for t in byid.values()):
        rep.error("G4-15", path, "Add integration/end-to-end test tasks (layer 'test') before code generation starts.")


def check(sql_path, erd_path=None, backlog_path=None, ledger_tables=None, shared_tables=(), tenancy="rls", tenant_col="tenant_id"):
    rep = Report(GATE, CHECKS)
    rep.add_input(sql_path)
    model = parse_sql(read_text(sql_path))
    lt = {x.strip().lower() for x in ledger_tables} if ledger_tables else None
    shared = {x.strip().lower() for x in shared_tables}
    rep.options = {"tenancy": tenancy, "tenant_col": tenant_col,
                   "ledger_tables": sorted(lt) if lt is not None else None,
                   "shared_tables": sorted(shared)}
    _check_sql(rep, sql_path, model, lt, shared, tenancy, tenant_col)
    if erd_path:
        _check_erd(rep, erd_path, model)
    else:
        rep.skip("G4-11", "no --erd given")
    if backlog_path:
        _check_backlog(rep, backlog_path)
    else:
        for cid in ("G4-13", "G4-14", "G4-15"):
            rep.skip(cid, "no --backlog given")
    return rep


def backlog_order(path):
    """Topological execution order for a valid backlog (stable, by listing order)."""
    data = read_json(path)
    tasks = {t["id"]: t for t in data["tasks"]}
    order, seen = [], set()

    def visit(i):
        if i in seen:
            return
        seen.add(i)
        for d in _task_dependencies(tasks[i]):
            visit(d)
        order.append(i)

    for i in tasks:
        visit(i)
    return order
