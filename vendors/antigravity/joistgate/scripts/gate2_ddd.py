"""Gate 2: Domain-driven design boundaries, checked on a context-map manifest (JSON)."""
import re

from common import Report, read_json, ArchError

GATE = "GATE_2_DDD"

CHECKS = {
    "G2-01": "Every context has a valid classification and at least one is core",
    "G2-02": "Each aggregate root belongs to exactly one bounded context",
    "G2-03": "Each database table is owned by exactly one bounded context",
    "G2-04": "Relationships reference known contexts and never use a shared database",
    "G2-05": "Event-based relationships use the outbox pattern",
    "G2-06": "External systems are integrated through an anti-corruption layer",
    "G2-07": "Relationship patterns are valid and any shared kernel is justified",
    "G2-08": "The ledger context is isolated and only fed by signed events",
    "G2-09": "Glossary terms are defined per context with real definitions",
    "G2-10": "Context dependencies contain no cycles",
}

CLASSES = {"core", "supporting", "generic"}
PATTERNS = {"acl", "shared-kernel", "customer-supplier", "ohs", "published-language", "conformist", "partnership"}
MECHANISMS = {"event", "rest", "grpc", "queue"}
LEDGER_NAME = re.compile(r"ledger|accounting", re.I)


def check(path):
    data = read_json(path)
    if not isinstance(data, dict) or not isinstance(data.get("contexts"), list):
        raise ArchError("%s must be an object with a 'contexts' list" % path)
    rep = Report(GATE, CHECKS)
    rep.add_input(path)

    contexts = data["contexts"]
    names = []
    for c in contexts:
        if not isinstance(c, dict) or not c.get("name"):
            rep.error("G2-01", path, "Every context needs a non-empty 'name'.")
            continue
        for field in ("tables", "aggregate_roots"):
            values = c.get(field, [])
            if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
                raise ArchError("context %s: %s must be a list of strings" % (c["name"], field))
        names.append(c["name"])
    for n in set(names):
        if names.count(n) > 1:
            rep.error("G2-01", n, "Context name is duplicated.")
    for c in contexts:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        if c.get("classification") not in CLASSES:
            rep.error("G2-01", c["name"], "classification must be one of: core, supporting, generic.")
    if not any(isinstance(c, dict) and c.get("classification") == "core" for c in contexts):
        rep.error("G2-01", path, "Mark at least one context as core (the differentiating domain).")

    # G2-02 aggregate roots
    owner = {}
    for c in contexts:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        roots = c.get("aggregate_roots") or []
        if not roots:
            rep.error("G2-02", c["name"], "Declare at least one aggregate root.")
        for r in roots:
            owner.setdefault(r, []).append(c["name"])
    for r, owners in owner.items():
        if len(owners) > 1:
            rep.error("G2-02", r, "Aggregate root appears in several contexts (%s). Keep one owner and translate through an ACL elsewhere." % ", ".join(owners))

    # G2-03 tables
    towner = {}
    for c in contexts:
        if isinstance(c, dict) and c.get("name"):
            for t in c.get("tables") or []:
                towner.setdefault(t, []).append(c["name"])
    for t, owners in towner.items():
        if len(owners) > 1:
            rep.error("G2-03", t, "Table is owned by several contexts (%s). Contexts must not share tables." % ", ".join(owners))

    external = {e.get("name"): e for e in data.get("external_systems") or [] if isinstance(e, dict)}
    known = set(names) | set(external)

    # G2-06 external systems
    for name, e in external.items():
        if e.get("acl") is not True:
            rep.error("G2-06", name, "External system needs 'acl': true (an anti-corruption layer in front of it).")
        if e.get("integrated_by") not in names:
            rep.error("G2-06", name, "'integrated_by' must name exactly one existing context.")

    rels = [r for r in data.get("relationships") or [] if isinstance(r, dict)]
    edges = {}
    for r in rels:
        up, down = r.get("upstream"), r.get("downstream")
        where = "%s -> %s" % (up, down)
        for end in (up, down):
            if end not in known:
                rep.error("G2-04", where, "Unknown context or external system '%s'." % end)
        mech = r.get("mechanism")
        if mech not in MECHANISMS:
            rep.error("G2-04", where, "mechanism must be one of event, rest, grpc, queue (shared databases and cross-context joins are not allowed).")
        pattern = r.get("pattern")
        if pattern not in PATTERNS:
            rep.error("G2-07", where, "pattern must be one of: %s." % ", ".join(sorted(PATTERNS)))
        if pattern == "shared-kernel" and not str(r.get("justification", "")).strip():
            rep.error("G2-07", where, "A shared kernel needs a written 'justification'.")
        if mech == "event" and r.get("outbox") is not True:
            rep.error("G2-05", where, "Event relationships must set 'outbox': true (publish from the same transaction as the state change).")
        if (up in external or down in external) and pattern != "acl":
            rep.error("G2-06", where, "Relationships with external systems must use pattern 'acl'.")
        if up in names and down in names and pattern != "partnership" and mech != "event":  # events are asynchronous: they break the cycle
            edges.setdefault(up, set()).add(down)

    # G2-08 ledger isolation
    ledger = [c for c in contexts if isinstance(c, dict) and LEDGER_NAME.search(c.get("name", ""))]
    if not ledger:
        rep.warn("G2-08", path, "No ledger/accounting context found. Ignore if the product has no accounting.")
    for lc in ledger:
        lname = lc["name"]
        for t in lc.get("tables") or []:
            for other in towner.get(t, []):
                if other != lname:
                    rep.error("G2-08", t, "Ledger table also owned by %s." % other)
        for r in rels:
            if r.get("downstream") == lname:
                if r.get("mechanism") != "event" or r.get("signed") is not True:
                    rep.error("G2-08", "%s -> %s" % (r.get("upstream"), lname),
                              "Postings into the ledger must arrive as events with 'signed': true, never as direct calls.")

    # G2-09 glossary
    gloss = data.get("glossary") or {}
    for term, per in gloss.items():
        if not isinstance(per, dict) or not per:
            rep.error("G2-09", term, "Define the term per context: {\"<Context>\": \"<definition>\"}.")
            continue
        for ctx, definition in per.items():
            if ctx not in names:
                rep.error("G2-09", term, "Glossary references unknown context '%s'." % ctx)
            elif not isinstance(definition, str) or len(definition.strip()) < 10:
                rep.error("G2-09", "%s/%s" % (term, ctx), "Definition is missing or too short to be useful.")
    for r, owners in owner.items():
        if r not in gloss:
            rep.warn("G2-09", r, "Aggregate root has no glossary entry.")

    # G2-10 cycles
    state = {}

    def visit(n, path_):
        state[n] = 1
        for m in sorted(edges.get(n, ())):
            if state.get(m) == 1:
                rep.warn("G2-10", " -> ".join(path_ + [n, m]), "Dependency cycle between contexts. Break it with an event or a partnership relationship.")
            elif state.get(m) is None:
                visit(m, path_ + [n])
        state[n] = 2

    for n in sorted(edges):
        if state.get(n) is None:
            visit(n, [])
    return rep
