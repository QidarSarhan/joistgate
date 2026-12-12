"""Regression tests for defects found by an independent Antigravity review (each reproduced first)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import SandboxCase  # noqa: E402


class SkippedChecksAreNotClaimed(SandboxCase):
    def assert_stamp_skip_accuracy(self, rep, skipped):
        self.assertEqual(rep.status, "PASSED", rep.text())
        for data in (rep.stamp(), rep.to_dict()):
            for cid in skipped:
                self.assertNotIn(cid, data["checks_run"])
                self.assertTrue(data["checks_skipped"][cid])
        for cid in skipped:
            self.assertIn(cid, rep.text())

    def test_stamp_non_rls_tenancy_records_skip_and_keeps_warning(self):
        for tenancy in ("schema", "database"):
            with self.subTest(tenancy=tenancy):
                rep = self.g4(tenancy=tenancy)
                self.assert_stamp_skip_accuracy(rep, ("G4-03",))
                self.assertIn("G4-03", self.ids(rep, "warn"))
                self.assertEqual(rep.stamp()["options"]["tenancy"], tenancy)

    def test_stamp_undetected_ledger_checks_are_skipped(self):
        import gate4_data
        self.edit("schema.sql", "journal", "jrnl")
        rep = gate4_data.check(self.path("schema.sql"))
        self.assert_stamp_skip_accuracy(rep, ("G4-04", "G4-05", "G4-07"))
        self.assertIn("G4-04", self.ids(rep, "warn"))

    def test_stamp_ledger_without_debit_credit_skips_balance_only(self):
        import gate4_data
        self.write("one.sql", "CREATE TABLE ledger_entries (id uuid PRIMARY KEY, "
                   "created_at timestamp, created_by uuid, idempotency_key uuid, "
                   "content_hash text); REVOKE UPDATE, DELETE ON ledger_entries FROM app;")
        rep = gate4_data.check(self.path("one.sql"), tenancy="database")
        self.assert_stamp_skip_accuracy(rep, ("G4-03", "G4-05"))
        for cid in ("G4-04", "G4-07"):
            self.assertIn(cid, rep.stamp()["checks_run"])

    def test_stamp_records_normalized_effective_gate4_options(self):
        rep = self.g4(shared_tables=(" Currencies ", "currencies"))
        expected = {"tenancy": "rls", "tenant_col": "tenant_id",
                    "ledger_tables": None, "shared_tables": ["currencies"]}
        self.assertEqual(rep.stamp()["options"], expected)
        self.assertEqual(rep.to_dict()["options"], expected)
        rep = self.g4(ledger_tables=(" Unknown ",), tenancy="schema", tenant_col="workspace_id")
        self.assert_stamp_skip_accuracy(rep, ("G4-03", "G4-04", "G4-05", "G4-07"))
        self.assertEqual(rep.stamp()["options"], {
            "tenancy": "schema", "tenant_col": "workspace_id",
            "ledger_tables": ["unknown"], "shared_tables": []})

    def test_gate4_without_erd_or_backlog_does_not_claim_those_checks(self):
        import gate4_data
        rep = gate4_data.check(self.path("schema.sql"))
        self.assertEqual(rep.status, "PASSED")
        stamp = rep.stamp()
        for cid in ("G4-11", "G4-13", "G4-14", "G4-15"):
            self.assertNotIn(cid, stamp["checks_run"])
            self.assertIn(cid, stamp["checks_skipped"])
        self.assertIn("skipped:", rep.text())

    def test_full_gate4_runs_everything(self):
        rep = self.g4()
        self.assertEqual(rep.skipped, {})
        self.assertEqual(rep.stamp()["checks_run"], sorted(rep.checks))


class Gate2Events(SandboxCase):
    def test_event_relationships_do_not_form_a_cycle(self):
        ctx = json.loads(self.read("contexts.json"))
        a, b = ctx["contexts"][0]["name"], ctx["contexts"][1]["name"]
        ctx["relationships"] = [
            {"upstream": a, "downstream": b, "pattern": "customer-supplier", "mechanism": "event", "outbox": True},
            {"upstream": b, "downstream": a, "pattern": "customer-supplier", "mechanism": "event", "outbox": True},
        ]
        self.write("contexts.json", json.dumps(ctx))
        self.assertNotIn("G2-10", self.ids(self.g2(), "warn"))

    def test_synchronous_cycle_still_warns(self):
        ctx = json.loads(self.read("contexts.json"))
        a, b = ctx["contexts"][0]["name"], ctx["contexts"][1]["name"]
        ctx["relationships"] = [
            {"upstream": a, "downstream": b, "pattern": "customer-supplier", "mechanism": "rest"},
            {"upstream": b, "downstream": a, "pattern": "customer-supplier", "mechanism": "rest"},
        ]
        self.write("contexts.json", json.dumps(ctx))
        self.assertIn("G2-10", self.ids(self.g2(), "warn"))


class Gate4Parsing(SandboxCase):
    def test_policy_with_quoted_name_is_recognised(self):
        sql = self.read("schema.sql")
        import re
        self.assertTrue(re.search(r"CREATE POLICY \S+ ON", sql), "example needs a policy to mutate")
        self.write("schema.sql", re.sub(r"CREATE POLICY (\S+) ON", r'CREATE POLICY "tenant isolation" ON', sql))
        self.assertNotIn("G4-03", self.ids(self.g4()))

    def test_text_or_json_amount_is_rejected(self):
        import gate4_data
        for ctype in ("VARCHAR(30)", "TEXT", "JSONB"):
            sql = ("CREATE TABLE pay (id uuid PRIMARY KEY, price %s NOT NULL);\n" % ctype)
            self.write("one.sql", sql)
            rep = gate4_data.check(self.path("one.sql"), tenancy="database")
            self.assertRejects(rep, "G4-02")

    def test_erd_types_with_parentheses_are_accepted(self):
        erd = self.read("erd.md")
        first = erd.index("{\n") + 2
        erd = erd[:first] + "    varchar(255) note_text\n" + erd[first:]
        self.write("erd.md", erd)
        self.assertNotIn("G4-11", self.ids(self.g4()))


class Gate3Fixes(SandboxCase):
    def test_title_directive_before_diagram_type(self):
        c4 = self.read("c4.md")
        self.write("c4.md", c4.replace("C4Container\n", "title Booknook containers\nC4Container\n", 1))
        self.assertNotIn("G3-07", self.ids(self.g3()))

    def test_more_template_placeholders_are_caught(self):
        files = sorted(os.listdir(self.path("adr")))
        p = "adr/" + files[0]
        self.write(p, self.read(p) + "\nDecision driver: [justification]\n")
        self.assertRejects(self.g3(), "G3-04")

    def test_stateful_detected_from_technology_argument(self):
        c4 = self.read("c4.md")
        line = 'Container(cachex, "Order Store", "Redis 7", "Holds orders")\n'
        self.write("c4.md", c4.replace("C4Container\n", "C4Container\n" + line, 1))
        self.assertRejects(self.g3(), "G3-10")


class Gate1Fixes(SandboxCase):
    def test_list_number_does_not_hide_a_vague_word(self):
        self.edit("brd.md", "## Tenancy", "1. The checkout must be fast.\n\n## Tenancy")
        self.assertRejects(self.g1(), "G1-09")


if __name__ == "__main__":
    unittest.main()
