"""Gate 1: Business Requirements Document (BRD) and epics."""
import re

from common import Report, read_text, section_body, table_rows, headings

GATE = "GATE_1_BRD"

CHECKS = {
    "G1-01": "At least two actors or stakeholders are listed",
    "G1-02": "A permission (RBAC/ABAC) matrix table has 2+ roles and 2+ permission columns",
    "G1-03": "Latency SLAs state both p95 and p99 with numbers",
    "G1-04": "Peak throughput is stated as a number (RPS/TPS)",
    "G1-05": "Availability target is stated as a percentage",
    "G1-06": "RPO and RTO are both stated with numbers and units",
    "G1-07": "Failure behavior covers timeouts/retries, idempotency and degradation",
    "G1-08": "Every user story has As a / I want / so that and Given-When-Then criteria",
    "G1-09": "No vague adjectives (fast, scalable, secure, سريع, آمن...) on lines without a measurable target",
    "G1-10": "A tenancy / isolation model is stated",
    "G1-11": "Data hosting or regulatory constraints are stated",
    "G1-12": "Segregation of duties is addressed when money movement is in scope",
}

MEASURABLE = re.compile(
    r"(?<![\w.])\d+(?:[.,]\d+)?\s*(?:[%٪]|(?:ms|s|sec(?:onds?)?|minutes?|mins?|hours?|hrs?|days?|"
    r"req/s|requests?(?:/s| per second)?|users?|[kmgt]i?b|bytes?|rps|tps|"
    r"(?:ملي|مللي|ميلي|ميللي)\s+ثانية|ثواني?|ثانية|دقائق|دقيقة|ساعات|ساعة|أيام|ايام|يوم)(?![\w/]))"
    r"|(?:[<>]=?|[≤≥])\s*\d"
    r"|(?<!\w)(?:أقل|اقل|أكثر|اكثر|أكبر|اكبر)\s+من\s+\d"
    r"|(?<!\w)(?:لا\s+يتجاوز|لا\s+تتجاوز|على\s+الأقل|على\s+الأكثر)\s+\d",
    re.I,
)

VAGUE = re.compile(
    r"\b(fast|quick|quickly|scalable|user[- ]friendly|easy[- ]to[- ]use|secure|robust|seamless|seamlessly|intuitive|performant)\b",
    re.I,
)
# Arabic: optional conjunction/preposition prefix (و ف ب ل ك) and article (ال), then the adjective.
VAGUE_AR = re.compile(
    r"(?<!\w)(?:[وفبلك])?(?:ال)?("
    r"سريعة?|بسرعة|آمنة?|مرنة?|قابلة? للتوسع|سهلة? الاستخدام|بديهية?|سلسة?|قوية?|"
    r"عالية? الأداء|موثوقة?|فعالة?|ممتازة?"
    r")(?!\w)"
)
STORY = re.compile(r"^\s*(?:[-*]\s*)?\**\s*As an?\b", re.I)


def _items(body):
    n = 0
    for line in body:
        s = line.strip()
        if re.match(r"^[-*]\s+\S", s):
            n += 1
    for header, rows in table_rows(body):
        n += len(rows)
    return n


def check(path):
    text = read_text(path)
    lines = text.splitlines()
    rep = Report(GATE, CHECKS)
    rep.add_input(path)

    # G1-01 actors
    body, _ = section_body(lines, ["actor", "stakeholder"])
    if body is None or _items(body) < 2:
        rep.error("G1-01", path, "Add an 'Actors' section listing at least two actors (bullets or table rows).")

    # G1-02 RBAC matrix
    body, _ = section_body(lines, ["permission", "rbac", "abac", "access control"])
    ok = False
    if body is not None:
        for header, rows in table_rows(body):
            if len(rows) >= 2 and len(header) >= 3:
                ok = True
    if not ok:
        rep.error("G1-02", path, "Add a permissions table: one column for the role plus 2+ permission columns, 2+ role rows.")

    # G1-03..06 numbers
    if not re.search(r"p\s?95[^\n]{0,60}?\d+(\.\d+)?\s?(ms|s)\b", text, re.I):
        rep.error("G1-03", path, "State a p95 latency target with a number and unit, e.g. 'p95 < 200 ms'.")
    if not re.search(r"p\s?99[^\n]{0,60}?\d+(\.\d+)?\s?(ms|s)\b", text, re.I):
        rep.error("G1-03", path, "State a p99 latency target with a number and unit, e.g. 'p99 < 500 ms'.")
    if not re.search(r"\d[\d,.]*\s*(rps|tps|req/s|requests?\s*(per|/)\s*(second|s)\b)", text, re.I):
        rep.error("G1-04", path, "State peak throughput as a number, e.g. '500 RPS peak'.")
    if not (re.search(r"(availab|uptime)[^\n]{0,80}?\b9\d(\.\d+)?\s?%", text, re.I)
            or re.search(r"\b9\d(\.\d+)?\s?%[^\n]{0,40}(availab|uptime)", text, re.I)):
        rep.error("G1-05", path, "State an availability target as a percentage, e.g. 'availability 99.9%'.")
    unit = r"(s|sec|seconds?|m|min|minutes?|h|hr|hours?|d|days?)\b"
    for term in ("RPO", "RTO"):
        if not re.search(r"\b%s\b[^\n]{0,60}?\d+\s?%s" % (term, unit), text, re.I):
            rep.error("G1-06", path, "State %s with a number and unit, e.g. '%s < 15 min'." % (term, term))

    # G1-07 failure behavior
    body, _ = section_body(lines, ["failure", "edge case", "degrad", "resilien"])
    joined = "\n".join(body).lower() if body is not None else ""
    if body is None:
        rep.error("G1-07", path, "Add a 'Failure modes' section.")
    else:
        if not re.search(r"timeout|retry|retries", joined):
            rep.error("G1-07", path, "Failure section must state timeout and retry behavior.")
        if "idempot" not in joined:
            rep.error("G1-07", path, "Failure section must state the idempotency policy for repeated requests/webhooks.")
        if not re.search(r"degrad|fallback|offline", joined):
            rep.error("G1-07", path, "Failure section must state what keeps working when a dependency is down (degradation).")

    # G1-08 stories
    idx = [i for i, l in enumerate(lines) if STORY.match(l)]
    hs = [h[0] for h in headings(lines)]
    if not idx:
        rep.error("G1-08", path, "No user stories found. Write them as 'As a ..., I want ..., so that ...'.")
    for n, i in enumerate(idx):
        ends = [j for j in idx[n + 1:]] + [j for j in hs if j > i] + [len(lines)]
        block = "\n".join(lines[i:min(ends)])
        label = "line %d" % (i + 1)
        if not (re.search(r"\bI want\b", block, re.I) and re.search(r"\bso that\b", block, re.I)):
            rep.error("G1-08", label, "Story must read 'As a ..., I want ..., so that ...'.")
        for word in ("Given", "When", "Then"):
            if not re.search(r"\b%s\b" % word, block):
                rep.error("G1-08", label, "Story lacks a Gherkin '%s' step." % word)

    # G1-09 vague words
    for i, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith("#") or "vague-ok" in s or MEASURABLE.search(s):
            continue
        m = VAGUE.search(s) or VAGUE_AR.search(s)
        if m:
            rep.error("G1-09", "line %d" % (i + 1), "Vague word '%s' without a measurable target. Replace it with a number, or mark the line <!-- vague-ok -->." % m.group(1))

    # G1-10 / G1-11
    if not re.search(r"row[- ]level security|\brls\b|schema[- ]per[- ]tenant|database[- ]per[- ]tenant|shared (database|schema)|single[- ]tenant|tenant isolation", text, re.I):
        rep.error("G1-10", path, "State the tenancy model (row-level security, schema per tenant, database per tenant, or single-tenant).")
    if not re.search(r"data residency|residency|pdpl|gdpr|zatca|\beta\b|regulat|hosting", text, re.I):
        rep.error("G1-11", path, "State where data is hosted and which regulations apply (or that none do).")

    # G1-12 segregation of duties (warning)
    if re.search(r"ledger|payment|refund|payout|invoice", text, re.I) and not re.search(
        r"segregation|maker[- ]checker|four[- ]eyes|self[- ]approv|cannot approve", text, re.I
    ):
        rep.warn("G1-12", path, "Money movement is in scope but no segregation-of-duties rule is stated (who cannot approve their own transaction).")

    return rep
