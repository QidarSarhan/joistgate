"""Gate 3: Architecture decision records (MADR) and C4 diagrams in Mermaid.

The Mermaid check is a structural linter for the C4 subset, not a renderer.
Run mermaid-cli (mmdc) in CI as well if you need a full parse.
"""
import datetime
import os
import re
from pathlib import Path

from common import Report, split_args, unquote, ArchError

GATE = "GATE_3_ADR_C4"

CHECKS = {
    "G3-01": "Each ADR has title, Status, Date and the required MADR sections",
    "G3-02": "Each ADR lists at least two considered options",
    "G3-03": "Each ADR states negative consequences / trade-offs",
    "G3-04": "No template placeholders remain in an ADR",
    "G3-05": "ADRs cover database, tenancy, authentication and messaging",
    "G3-06": "C4 levels 1 (context), 2 (container) and 3 (component) are all present",
    "G3-07": "C4 Mermaid blocks are structurally valid and every reference resolves",
    "G3-08": "Every relationship names its protocol or technology",
    "G3-09": "Every container and component names its technology",
    "G3-10": "Stateful stores and brokers show failover, or carry an explicit SPOF waiver",
    "G3-11": "Asynchronous integrations mention a dead-letter queue",
    "G3-12": "Every declared element is connected to something",
}

STATUSES = {"draft", "proposed", "rejected", "accepted", "deprecated", "superseded"}
ELEMENT = re.compile(
    r"^(Person|Person_Ext|System|System_Ext|SystemDb|SystemDb_Ext|SystemQueue|SystemQueue_Ext|"
    r"Container|Container_Ext|ContainerDb|ContainerDb_Ext|ContainerQueue|ContainerQueue_Ext|"
    r"Component|Component_Ext|ComponentDb|ComponentDb_Ext|ComponentQueue|ComponentQueue_Ext)"
    r"\(\s*([A-Za-z_]\w*)\s*,(.*)\)\s*$"
)
BOUNDARY = re.compile(r"^(Enterprise_Boundary|System_Boundary|Container_Boundary|Boundary|Deployment_Node)\(\s*([A-Za-z_]\w*)\s*,(.*)\)\s*\{\s*$")
REL = re.compile(r"^(Rel|BiRel|Rel_U|Rel_D|Rel_L|Rel_R|Rel_Up|Rel_Down|Rel_Left|Rel_Right|Rel_Back)\(\s*([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*,(.*)\)\s*$")
IGNORED = re.compile(r"^(title\b|UpdateElementStyle|UpdateRelStyle|UpdateLayoutConfig|LAYOUT_|SHOW_|HIDE_|accTitle|accDescr)")
MITIGATION = re.compile(r"replica|failover|fail-over|\bha\b|cluster|standby|multi-az|replicated|sentinel|active-active|managed", re.I)
STATEFUL = re.compile(r"database|postgres|mysql|mariadb|redis|cache|broker|rabbitmq|kafka|queue|sqs|mongo|elasticsearch", re.I)
STATELESS_ROLE = re.compile(r"consumer|producer|worker|client|publisher|subscriber|adapter", re.I)
QUEUEISH = re.compile(r"queue|broker|rabbitmq|kafka|sqs|worker", re.I)
LEVELS = {"C4Context": 1, "C4Container": 2, "C4Component": 3}


def _quotes_ok(line):
    return line.count('"') % 2 == 0


def _parens_ok(line):
    depth, inq = 0, False
    for ch in line:
        if ch == '"':
            inq = not inq
        elif not inq:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False
    return depth == 0


def _mermaid_blocks(text):
    return re.findall(r"```mermaid\s*\n(.*?)```", text, re.S)


def _check_adr(rep, path, text, placeholders_ok=False):
    where = os.path.basename(path)
    lines = text.splitlines()
    if not any(l.startswith("# ") for l in lines):
        rep.error("G3-01", where, "Missing a '# Title' heading.")
    m = re.search(r"^\s*[-*]?\s*\**Status\**:\s*\**\s*([A-Za-z]+)", text, re.M | re.I)
    if not m or m.group(1).lower() not in STATUSES:
        rep.error("G3-01", where, "Add 'Status: proposed|accepted|rejected|deprecated|superseded by ...'.")
    m = re.search(r"^\s*[-*]?\s*\**Date\**:\s*\**\s*(\d{4}-\d{2}-\d{2})", text, re.M | re.I)
    valid_date = False
    if m:
        try:
            datetime.date.fromisoformat(m.group(1))
            valid_date = True
        except ValueError:
            pass
    if not valid_date:
        rep.error("G3-01", where, "Add a real 'Date: YYYY-MM-DD'.")
    heads = [l.lstrip("#").strip().lower() for l in lines if l.startswith("##")]
    for needed in ("context and problem statement", "considered options", "decision outcome"):
        if not any(needed in h for h in heads):
            rep.error("G3-01", where, "Missing section '## %s'." % needed.title())
    if not any("pros and cons" in h for h in heads):
        rep.error("G3-01", where, "Missing section '## Pros and Cons of the Options'.")
    if not any("consequences" in h for h in heads):
        rep.error("G3-01", where, "Missing a Consequences section.")

    # G3-02 options
    opts = 0
    in_opts = False
    for l in lines:
        if l.startswith("#"):
            in_opts = "considered options" in l.lower()
            continue
        if in_opts and re.match(r"^\s*[-*]\s+\S", l):
            opts += 1
    if opts < 2:
        rep.error("G3-02", where, "List at least two considered options (the chosen one and a real alternative).")

    # G3-03 negatives
    if not re.search(r"negative|bad, because", text, re.I):
        rep.error("G3-03", where, "State negative consequences or 'Bad, because ...' trade-offs.")

    # G3-04 placeholders
    if not placeholders_ok and re.search(r"\\?\[[^\]\n]*(short title|option [0-9]|argument [a-z]|argument\b|justification|what gets|two or three sentences|YYYY|list everyone|driver [0-9])[^\]\n]*\\?\]", text, re.I):
        rep.error("G3-04", where, "Template placeholders such as [short title] or [Option 1] are still present.")


def _parse_c4(rep, block, label):
    """Return (level, elements, rels, waivers) or None."""
    elements, rels, waivers = {}, [], []
    level = None
    depth = 0
    for n, raw in enumerate(block.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        where = "%s line %d" % (label, n)
        if line.startswith("%%"):
            m = re.match(r"%%\s*spof-accepted:\s*([A-Za-z_]\w*)\s*[-:\u2014]*\s*(.*)$", line)
            if m:
                waivers.append((m.group(1), m.group(2).strip()))
            continue
        if level is None and IGNORED.match(line):
            continue  # a title or layout directive may come before the diagram type
        if level is None:
            if line in LEVELS or line in ("C4Dynamic", "C4Deployment"):
                level = LEVELS.get(line, 0)
                continue
            rep.error("G3-07", where, "Diagram must start with C4Context, C4Container or C4Component.")
            return None
        if not _quotes_ok(line) or not _parens_ok(line):
            rep.error("G3-07", where, "Unbalanced quotes or parentheses.")
            continue
        if line == "}":
            depth -= 1
            if depth < 0:
                rep.error("G3-07", where, "Closing brace without an open boundary.")
                depth = 0
            continue
        if IGNORED.match(line):
            continue
        m = BOUNDARY.match(line)
        if m:
            depth += 1
            continue
        m = ELEMENT.match(line)
        if m:
            kind, eid, rest = m.group(1), m.group(2), split_args(m.group(3))
            if eid in elements:
                rep.error("G3-07", where, "Duplicate element id '%s'." % eid)
            elements[eid] = {"kind": kind, "args": [unquote(a) for a in rest]}
            continue
        m = REL.match(line)
        if m:
            rels.append({"from": m.group(2), "to": m.group(3), "args": [unquote(a) for a in split_args(m.group(4))], "where": where})
            continue
        rep.error("G3-07", where, "Unrecognized C4 line: %s" % line[:60])
    if depth != 0:
        rep.error("G3-07", label, "Unclosed boundary '{' block.")
    return level, elements, rels, waivers


def check(adr_dir, c4_path):
    rep = Report(GATE, CHECKS)
    adr_base = Path(adr_dir).resolve()
    adr_files = []
    if adr_base.is_dir():
        with os.scandir(adr_base) as entries:
            for entry in entries:
                if not entry.name.startswith(".") and os.path.normcase(entry.name).endswith(".md"):
                    if len(adr_files) == 256:
                        raise ArchError("ADR directory exceeds the limit of 256 Markdown files: %s" % adr_dir)
                    adr_files.append(entry.name)
    if not adr_files:
        raise ArchError("no ADR files (*.md) found in %s" % adr_dir)
    adr_texts = []
    for name in sorted(adr_files):
        p = os.path.join(adr_dir, name)
        t = rep.read_text(adr_base / name, base=adr_base, total_limit=16 * 1024 * 1024)
        adr_texts.append(t)
        _check_adr(rep, p, t)

    joined = " ".join(adr_texts).lower()
    titles = " ".join(ln.lower() for t in adr_texts for ln in t.splitlines() if ln.startswith("# "))
    for label, rx in (
        ("database", r"database|postgres|mysql|storage"),
        ("multi-tenancy", r"tenan"),
        ("authentication", r"auth|identity|sso|oauth"),
        ("messaging", r"queue|broker|event|messag|outbox"),
    ):
        if not re.search(rx, titles):
            rep.warn("G3-05", "adr/", "No ADR title covers %s." % label)

    c4 = rep.read_text(c4_path)
    blocks = _mermaid_blocks(c4)
    if not blocks:
        rep.error("G3-06", c4_path, "No ```mermaid blocks found.")
        return rep
    levels_seen = set()
    all_elements = []
    for i, b in enumerate(blocks, 1):
        label = "diagram %d" % i
        parsed = _parse_c4(rep, b, label)
        if parsed is None:
            continue
        level, elements, rels, waivers = parsed
        if level in (1, 2, 3):
            levels_seen.add(level)
        connected = set()
        for r in rels:
            for end in (r["from"], r["to"]):
                if end not in elements:
                    rep.error("G3-07", r["where"], "Relationship references undeclared element '%s'." % end)
            connected.update((r["from"], r["to"]))
            if len(r["args"]) < 2 or not r["args"][1].strip():
                rep.error("G3-08", r["where"], "Name the protocol/technology as the 4th argument, e.g. \"HTTPS / JSON\".")
        for eid, e in elements.items():
            kind, args = e["kind"], e["args"]
            if kind.startswith(("Container", "Component")) and not kind.endswith("_Ext"):
                if len(args) < 2 or not args[1].strip():
                    rep.error("G3-09", "%s %s" % (label, eid), "Give the technology as the 3rd argument, e.g. \"PostgreSQL 16\".")
            if eid not in connected:
                rep.warn("G3-12", "%s %s" % (label, eid), "Element has no relationships.")
        if level == 2:
            waived = {w[0] for w in waivers if w[1]}
            for eid, e in elements.items():
                if e["kind"].endswith("_Ext") or not e["kind"].startswith(("Container", "System")):
                    continue
                text = " ".join(e["args"])
                label_text = e["args"][0] if e["args"] else ""
                tech_text = e["args"][1] if len(e["args"]) > 1 else ""
                stateless = bool(STATELESS_ROLE.search(label_text))
                stateful = (e["kind"] in ("ContainerDb", "ContainerQueue") or bool(STATEFUL.search(tech_text))
                            or (bool(STATEFUL.search(label_text)) and not stateless))
                if stateful and not MITIGATION.search(text) and eid not in waived:
                    rep.error("G3-10", "%s %s" % (label, eid),
                              "Stateful component has no failover/replication in its description. Describe it, or add a reviewed waiver line: %%%% spof-accepted: %s - reason" % eid)
            for eid, e in elements.items():
                if QUEUEISH.search(" ".join(e["args"])) or e["kind"].endswith("Queue"):
                    if not re.search(r"dead[- ]letter|\bdlq\b", c4 + " " + joined, re.I):
                        rep.error("G3-11", "%s %s" % (label, eid), "Async processing is present but no dead-letter queue is mentioned in the C4 text or any ADR.")
                    break
    for lvl, name in ((1, "C4Context"), (2, "C4Container"), (3, "C4Component")):
        if lvl not in levels_seen:
            rep.error("G3-06", c4_path, "Missing %s diagram (level %d)." % (name, lvl))
    return rep
