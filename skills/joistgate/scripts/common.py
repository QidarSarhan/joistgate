"""Shared report, stamp and rollback helpers for the JoistGate gate checkers.

Standard library only. A gate PASSES only when it has zero error findings.
Warnings never block. These are automated structural checks: they prove the
artifacts are well-formed and internally consistent, not that the design is good.
"""
import datetime
import hashlib
import json
import os

ERROR = "error"
WARN = "warn"

SCOPE_NOTE = (
    "Automated structural checks only. A PASSED gate means the artifacts are "
    "well-formed and consistent; it does not replace human design review."
)


class ArchError(Exception):
    """Unreadable or malformed input (usage problem, not a gate failure)."""


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise ArchError("cannot read %s: %s" % (path, exc)) from None


def read_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise ArchError("invalid JSON in %s: %s" % (path, exc)) from None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class Report:
    def __init__(self, gate, checks):
        self.gate = gate
        self.checks = checks  # id -> one-line description
        self.findings = []
        self.inputs = {}
        self.options = {}
        self.skipped = {}  # check id -> reason; skipped checks are never reported as run

    def add_input(self, path):
        if os.path.isfile(path):
            self.inputs[os.path.basename(path)] = sha256_file(path)

    def _add(self, cid, severity, where, message):
        if cid not in self.checks:
            raise KeyError("unknown check id " + cid)
        self.findings.append(
            {"id": cid, "severity": severity, "where": where, "message": message}
        )

    def skip(self, cid, reason):
        if cid not in self.checks:
            raise KeyError("unknown check id " + cid)
        self.skipped[cid] = reason

    def _run(self):
        return sorted(c for c in self.checks if c not in self.skipped)

    def error(self, cid, where, message):
        self._add(cid, ERROR, where, message)

    def warn(self, cid, where, message):
        self._add(cid, WARN, where, message)

    @property
    def errors(self):
        return [f for f in self.findings if f["severity"] == ERROR]

    @property
    def warnings(self):
        return [f for f in self.findings if f["severity"] == WARN]

    @property
    def status(self):
        return "REJECTED" if self.errors else "PASSED"

    def to_dict(self):
        return {
            "gate": self.gate,
            "status": self.status,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "findings": self.findings,
            "checks_run": self._run(),
            "checks_skipped": dict(sorted(self.skipped.items())),
            "inputs": self.inputs,
            "options": self.options,
            "scope": SCOPE_NOTE,
        }

    def stamp(self):
        """Approval stamp. Only exists for a gate that actually passed."""
        if self.status != "PASSED":
            return None
        return {
            "gate": self.gate,
            "status": "PASSED",
            "verified_by": "joistgate automated checks",
            "checks_run": self._run(),
            "checks_skipped": dict(sorted(self.skipped.items())),
            "warnings": len(self.warnings),
            "inputs_sha256": self.inputs,
            "options": self.options,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "scope": SCOPE_NOTE,
        }

    def rollback(self):
        """Rollback envelope for a rejected gate. None when the gate passed."""
        if self.status == "PASSED":
            return None
        return {
            "type": "ROLLBACK",
            "gate": self.gate,
            "reason": "%d blocking finding(s)" % len(self.errors),
            "remediation": [
                {"check": f["id"], "where": f["where"], "fix": f["message"]} for f in self.errors
            ],
            "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def text(self):
        lines = ["%s: %s (%d error(s), %d warning(s))" % (self.gate, self.status, len(self.errors), len(self.warnings))]
        if self.skipped:
            lines.append("  NOTE  not run: %s" % ", ".join("%s (%s)" % kv for kv in sorted(self.skipped.items())))
        for f in self.findings:
            lines.append("  %-5s %s [%s] %s" % (f["severity"].upper(), f["id"], f["where"], f["message"]))
        return "\n".join(lines)


# ---- small markdown helpers shared by gates 1 and 3 ----

import re  # noqa: E402

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def headings(lines):
    out = []
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def section_body(lines, keywords):
    """Text under the first heading whose title contains any keyword, up to the
    next heading of the same or higher level. Returns (body_lines, start_index) or (None, None)."""
    hs = headings(lines)
    for n, (i, level, title) in enumerate(hs):
        if any(k in title.lower() for k in keywords):
            end = len(lines)
            for j, lvl, _ in hs[n + 1:]:
                if lvl <= level:
                    end = j
                    break
            return lines[i + 1:end], i
    return None, None


def table_rows(lines):
    """Markdown tables inside lines: list of (header_cells, [row_cells...])."""
    tables = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i])
                i += 1
            cells = [[c.strip() for c in b.strip().strip("|").split("|")] for b in block]
            if len(cells) >= 2 and all(re.fullmatch(r":?-{2,}:?", c) for c in cells[1] if c):
                tables.append((cells[0], cells[2:]))
        else:
            i += 1
    return tables


def split_args(text):
    """Split on commas that are outside double quotes."""
    args, cur, inq = [], [], False
    for ch in text:
        if ch == '"':
            inq = not inq
            cur.append(ch)
        elif ch == "," and not inq:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    args.append("".join(cur).strip())
    return args


def unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    return s
