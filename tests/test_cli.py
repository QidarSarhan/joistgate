import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import SandboxCase, SCRIPTS, gate4_data  # noqa: E402

CLI = os.path.join(SCRIPTS, "joistgate.py")


def run(*args, cwd=None):
    return subprocess.run([sys.executable, "-I", CLI, *args], capture_output=True,
                          text=True, encoding="utf-8", cwd=cwd)


class Cli(SandboxCase):
    def test_run_passes_on_example_and_writes_stamps(self):
        out = self.path("out")
        r = run("run", "--config", self.path("joistgate.json"), "--out-dir", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        stamps = sorted(os.listdir(out))
        self.assertEqual(len(stamps), 4)
        self.assertTrue(all(s.endswith(".stamp.json") for s in stamps))
        with open(os.path.join(out, stamps[0])) as fh:
            stamp = json.load(fh)
        self.assertEqual(stamp["status"], "PASSED")
        self.assertRegex(stamp["timestamp"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertTrue(all(len(v) == 64 for v in stamp["inputs_sha256"].values()))

    def test_rejected_gate_exit_1_writes_rollback_and_no_stamp(self):
        self.edit("brd.md", "99.9%", "high")
        stamp, rollback = os.path.join(self.dir, "s.json"), os.path.join(self.dir, "r.json")
        r = run("gate1", "--brd", self.path("brd.md"), "--stamp", stamp, "--rollback", rollback, cwd=self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.exists(stamp), "a rejected gate must never produce a PASSED stamp")
        with open(rollback) as fh:
            env = json.load(fh)
        self.assertEqual(env["type"], "ROLLBACK")
        self.assertEqual(env["remediation"][0]["check"], "G1-05")

    def test_passed_gate_writes_stamp_and_no_rollback(self):
        stamp, rollback = os.path.join(self.dir, "s.json"), os.path.join(self.dir, "r.json")
        r = run("gate2", "--contexts", self.path("contexts.json"), "--stamp", stamp, "--rollback", rollback, cwd=self.dir)
        self.assertEqual(r.returncode, 0)
        self.assertTrue(os.path.exists(stamp))
        self.assertFalse(os.path.exists(rollback))

    def test_json_output_shape(self):
        r = run("gate4", "--sql", self.path("schema.sql"), "--erd", self.path("erd.md"), "--backlog", self.path("backlog.json"), "--json")
        data = json.loads(r.stdout)
        self.assertEqual(data["gate"], "GATE_4_ERD")
        self.assertEqual(data["status"], "PASSED")
        self.assertIn("G4-05", data["checks_run"])
        self.assertIn("scope", data)

    def test_missing_file_is_usage_error(self):
        r = run("gate1", "--brd", os.path.join(self.dir, "nope.md"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("cannot read", r.stderr)

    def test_invalid_json_is_usage_error(self):
        self.write("contexts.json", "{not json")
        r = run("gate2", "--contexts", self.path("contexts.json"))
        self.assertEqual(r.returncode, 2)

    def test_order_command(self):
        r = run("order", "--backlog", self.path("backlog.json"))
        self.assertEqual(r.returncode, 0)
        lines = [l.split(". ")[1] for l in r.stdout.strip().splitlines()]
        self.assertLess(lines.index("T1"), lines.index("T2"))
        self.assertLess(lines.index("T8"), lines.index("T10"))

    def test_ledger_and_shared_table_flags(self):
        self.edit("schema.sql", "CREATE TABLE tenants (", "CREATE TABLE currencies (\n  code CHAR(3) PRIMARY KEY\n);\nCREATE TABLE tenants (")
        bad = run("gate4", "--sql", self.path("schema.sql"))
        self.assertEqual(bad.returncode, 1)
        good = run("gate4", "--sql", self.path("schema.sql"), "--shared-tables", "currencies")
        self.assertEqual(good.returncode, 0, good.stdout)


class Week14JoistGate(SandboxCase):
    def test_comments_inside_literals(self):
        literal = "CREATE TABLE t (id int, label text DEFAULT '-- None -- /* literal */');"
        self.assertEqual(gate4_data._strip_comments(literal + " -- real comment"), literal + " ")
        self.assertIn("t", gate4_data.parse_sql(literal)["tables"])
        dollar = "SELECT $$-- text /* text */;$$;"
        self.assertEqual(gate4_data._split_statements(gate4_data._strip_comments(dollar)), [dollar[:-1]])

        tagged = "SELECT $tag$$$ $TAG$ $other$ -- text /* text */;$tag$;"
        sql = tagged + " -- real comment\nSELECT 2;"
        self.assertEqual(gate4_data._split_statements(gate4_data._strip_comments(sql)), [tagged[:-1], "SELECT 2"])

    def test_pg_dump_keys(self):
        sql = ("CREATE TABLE child (id int, parent_id int); CREATE TABLE parent (id int); "
               "ALTER TABLE ONLY parent ADD CONSTRAINT parent_pk PRIMARY KEY (id); "
               "ALTER TABLE child ADD PRIMARY KEY (id), "
               "ADD CONSTRAINT child_fk FOREIGN KEY (parent_id) REFERENCES parent(id);")
        self.write("schema.sql", sql)
        model = gate4_data.parse_sql(sql)
        self.assertEqual(model["tables"]["child"]["fks"][0]["ref"], "parent")
        self.assertEqual(model["tables"]["child"]["pk"], ["id"])
        self.assertEqual(gate4_data.check(self.path("schema.sql"), tenancy="schema").status, "PASSED")

    def test_malformed_shapes(self):
        for field in ("tables", "aggregate_roots"):
            self.write("bad.json", json.dumps({"contexts": [{"name": "Example", field: 3}]}))
            self.assert_usage_error(run("gate2", "--contexts", self.path("bad.json")), field)
        self.write("bad.json", json.dumps({"tasks": [{"id": "T1", "depends_on": "T2"}]}))
        self.assert_usage_error(run("order", "--backlog", self.path("bad.json")), "depends_on")
        self.assert_usage_error(run("gate4", "--sql", self.path("schema.sql"),
                                    "--backlog", self.path("bad.json")), "depends_on")

    def test_vague_words_need_a_metric(self):
        original = self.read("brd.md")
        for phrase, rejected in (("Fast in milestone 2", True), ("Fast at 50 ms", False),
                                 ("Scalable to 500 users", False), ("Fast at 200 req/s", False)):
            self.write("brd.md", original + "\n" + phrase + "\n")
            issues = [issue for issue in self.g1().findings if issue["id"] == "G1-09"]
            self.assertEqual(bool(issues), rejected, phrase)

    def test_project_path_escape(self):
        config = self.path("joistgate.json")
        self.assert_usage_error(run("run", "--config", config, "--out-dir", "../outside"), "project base")
        self.write("joistgate.json", json.dumps({"brd": "../outside.md"}))
        self.assert_usage_error(run("run", "--config", config), "project base")
        for option in ("--stamp", "--rollback"):
            self.assert_usage_error(run("gate1", "--brd", self.path("brd.md"), option, "../outside",
                                        cwd=self.root), "project base")

    def assert_usage_error(self, result, message):
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
