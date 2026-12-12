#!/usr/bin/env python3
"""JoistGate gate runner.

  joistgate.py gate1 --brd docs/brd.md
  joistgate.py gate2 --contexts docs/contexts.json
  joistgate.py gate3 --adr docs/adr --c4 docs/c4.md
  joistgate.py gate4 --sql db/schema.sql [--erd docs/erd.md] [--backlog docs/backlog.json]
                     [--ledger-tables a,b] [--shared-tables x,y] [--tenancy rls|schema|database]
  joistgate.py run   --config joistgate.json [--out-dir DIR]
  joistgate.py order --backlog docs/backlog.json

Common options: --json (machine output), --stamp FILE (written only if the gate
passes), --rollback FILE (written only if it is rejected).
Exit codes: 0 passed, 1 rejected, 2 usage or unreadable input.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gate1_brd  # noqa: E402
import gate2_ddd  # noqa: E402
import gate3_adr_c4  # noqa: E402
import gate4_data  # noqa: E402
from common import ArchError, read_json  # noqa: E402


def _csv(value):
    return [x for x in (value or "").split(",") if x.strip()]


def _project_path(base, value):
    resolved = (Path(base) / value).resolve()
    try:
        resolved.relative_to(base)
    except ValueError:
        raise ArchError("path must stay under project base: %s" % value) from None
    return str(resolved)


def _emit(rep, args):
    if args.json:
        print(json.dumps(rep.to_dict(), indent=2))
    else:
        print(rep.text())
    for path, payload in ((getattr(args, "stamp", None), rep.stamp()), (getattr(args, "rollback", None), rep.rollback())):
        if path and payload:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
    return 0 if rep.status == "PASSED" else 1


def _run_config(args):
    cfg_path = os.path.realpath(args.config)
    cfg = read_json(cfg_path)
    base = os.path.dirname(cfg_path)

    if not isinstance(cfg, dict):
        raise ArchError("config must be a JSON object")
    paths = {key: _project_path(base, cfg[key]) for key in
             ("brd", "contexts", "adr_dir", "c4", "sql", "erd", "backlog") if cfg.get(key)}
    out_dir = _project_path(base, args.out_dir) if args.out_dir else None

    def p(key):
        return paths.get(key)

    reports = []
    if p("brd"):
        reports.append(gate1_brd.check(p("brd")))
    if p("contexts"):
        reports.append(gate2_ddd.check(p("contexts")))
    if p("adr_dir") and p("c4"):
        reports.append(gate3_adr_c4.check(p("adr_dir"), p("c4")))
    if p("sql"):
        reports.append(gate4_data.check(
            p("sql"), p("erd"), p("backlog"), cfg.get("ledger_tables"), cfg.get("shared_tables") or [],
            cfg.get("tenancy", "rls"), cfg.get("tenant_column", "tenant_id")))
    if not reports:
        raise ArchError("config lists no artifacts to check")
    worst = 0
    for rep in reports:
        if args.json:
            print(json.dumps(rep.to_dict()))
        else:
            print(rep.text())
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            for suffix, payload in (("stamp", rep.stamp()), ("rollback", rep.rollback())):
                if payload:
                    with open(_project_path(base, os.path.join(out_dir, "%s.%s.json" % (rep.gate.lower(), suffix))), "w", encoding="utf-8") as fh:
                        json.dump(payload, fh, indent=2)
        if rep.status != "PASSED":
            worst = 1
    return worst


def main(argv=None):
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            if _stream.isatty():
                _stream.reconfigure(errors="backslashreplace")
            else:  # pipes and files: always UTF-8, so Arabic reads the same everywhere
                _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--stamp")
        sp.add_argument("--rollback")

    s = sub.add_parser("gate1"); s.add_argument("--brd", required=True); common(s)
    s = sub.add_parser("gate2"); s.add_argument("--contexts", required=True); common(s)
    s = sub.add_parser("gate3"); s.add_argument("--adr", required=True); s.add_argument("--c4", required=True); common(s)
    s = sub.add_parser("gate4")
    s.add_argument("--sql", required=True)
    s.add_argument("--erd")
    s.add_argument("--backlog")
    s.add_argument("--ledger-tables")
    s.add_argument("--shared-tables")
    s.add_argument("--tenancy", choices=("rls", "schema", "database"), default="rls")
    s.add_argument("--tenant-column", default="tenant_id")
    common(s)
    s = sub.add_parser("run"); s.add_argument("--config", required=True); s.add_argument("--out-dir"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("order"); s.add_argument("--backlog", required=True)

    args = ap.parse_args(argv)
    try:
        base = Path.cwd().resolve()
        for key in ("stamp", "rollback"):
            value = getattr(args, key, None)
            if value:
                setattr(args, key, _project_path(base, value))
        if args.cmd == "gate1":
            return _emit(gate1_brd.check(args.brd), args)
        if args.cmd == "gate2":
            return _emit(gate2_ddd.check(args.contexts), args)
        if args.cmd == "gate3":
            return _emit(gate3_adr_c4.check(args.adr, args.c4), args)
        if args.cmd == "gate4":
            rep = gate4_data.check(args.sql, args.erd, args.backlog, _csv(args.ledger_tables) or None,
                                   _csv(args.shared_tables), args.tenancy, args.tenant_column)
            return _emit(rep, args)
        if args.cmd == "run":
            return _run_config(args)
        if args.cmd == "order":
            rep = gate4_data.check.__globals__["Report"]("ORDER", {"G4-13": ""})
            for i, task in enumerate(gate4_data.backlog_order(args.backlog), 1):
                print("%2d. %s" % (i, task))
            return 0
    except (ArchError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    except (TypeError, AttributeError) as exc:
        print("error: malformed input: %s" % exc, file=sys.stderr)
        return 2
    except KeyError as exc:
        print("error: malformed input, missing key %s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
