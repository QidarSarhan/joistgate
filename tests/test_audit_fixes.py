import hashlib
import json
import os
from pathlib import Path
import shlex
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import REPO, ROOT, SandboxCase, gate1_brd  # noqa: E402
from test_cli import run  # noqa: E402
import common  # noqa: E402
import joistgate  # noqa: E402


class AuditFixes(SandboxCase):
    def assert_usage_error(self, result, message):
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_size_cap_on_text_json_and_config(self):
        for subcommand, option in (("gate1", "--brd"), ("gate2", "--contexts"),
                                   ("gate4", "--sql"), ("order", "--backlog"),
                                   ("run", "--config")):
            with self.subTest(subcommand=subcommand):
                path = self.path("oversized")
                with open(path, "wb") as fh:
                    fh.truncate(common.MAX_INPUT_BYTES + 1)
                self.assert_usage_error(run(subcommand, option, path), "size limit")

    def test_adr_collection_size_cap(self):
        directory = Path(self.path("adr"))
        # Four full-sized inputs consume the budget. A fifth byte is refused.
        for index in range(5):
            path = directory / ("%04d.md" % (index + 10))
            with path.open("wb") as fh:
                fh.truncate(common.MAX_INPUT_BYTES if index < 4 else 1)
        self.assert_usage_error(run("gate3", "--adr", str(directory),
                                    "--c4", self.path("c4.md")), "size limit")

    def test_adr_collection_count_cap(self):
        directory = Path(self.path("adr"))
        for index in range(257):
            (directory / ("extra-%03d.md" % index)).touch()
        self.assert_usage_error(run("gate3", "--adr", str(directory),
                                    "--c4", self.path("c4.md")), "256 Markdown files")

    def symlink(self, link, target):
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("File symlinks unavailable: %s" % exc)

    def test_adr_link_cannot_leave_adr_directory(self):
        link = self.path("adr/9999-linked.md")
        self.symlink(link, self.path("brd.md"))
        self.assert_usage_error(run("gate3", "--adr", self.path("adr"),
                                    "--c4", self.path("c4.md")), "project base")
        self.assert_usage_error(run("run", "--config", self.path("joistgate.json")), "project base")

    def test_output_links_and_input_paths_are_refused(self):
        original = self.read("brd.md")
        self.assert_usage_error(run("gate1", "--brd", "brd.md", "--stamp", "brd.md",
                                    cwd=self.root), "overwrite an input")
        self.assert_usage_error(run("gate1", "--brd", "brd.md", "--stamp", "stamp.json",
                                    "--rollback", "brd.md", cwd=self.root), "overwrite an input")
        self.assertEqual(self.read("brd.md"), original)
        self.assertFalse(Path(self.path("stamp.json")).exists())

    def test_output_links_are_refused_in_both_modes(self):
        self.write("target.json", "keep")
        link = self.path("gate_1_brd.stamp.json")
        self.symlink(link, self.path("target.json"))
        self.assert_usage_error(run("gate1", "--brd", "brd.md", "--stamp", link,
                                    cwd=self.root), "symlink output")
        self.assert_usage_error(run("run", "--config", self.path("joistgate.json"),
                                    "--out-dir", self.root), "symlink output")
        self.assertEqual(self.read("target.json"), "keep")

    def test_failed_output_write_preserves_previous_record(self):
        path = Path(self.path("stamp.json"))
        path.write_text("previous record", encoding="utf-8")
        before = set(path.parent.iterdir())

        def fail_after_writing(payload, fh, **kwargs):
            fh.write("partial")
            self.assertEqual(path.read_text(encoding="utf-8"), "previous record")
            raise OSError("write interrupted")

        with patch.object(joistgate.json, "dump", side_effect=fail_after_writing):
            with self.assertRaisesRegex(OSError, "write interrupted"):
                joistgate._write_output(path, {"status": "PASSED"}, set())
        self.assertEqual(path.read_text(encoding="utf-8"), "previous record")
        self.assertEqual(set(path.parent.iterdir()), before)
        joistgate._write_output(path, {"status": "PASSED"}, set())
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"status": "PASSED"})

    def test_stamp_hashes_the_bytes_that_were_checked(self):
        path = Path(self.path("brd.md"))
        expected = hashlib.sha256(path.read_bytes()).hexdigest()
        decode = common._decode_text

        def replace_after_read(source, data):
            path.write_text("replacement", encoding="utf-8")
            return decode(source, data)

        with patch.object(common, "_decode_text", side_effect=replace_after_read):
            report = gate1_brd.check(str(path))
        self.assertEqual(report.status, "PASSED")
        self.assertEqual(report.stamp()["inputs_sha256"]["brd.md"], expected)

    def test_run_requires_all_four_gates_and_both_gate3_inputs(self):
        config = json.loads(self.read("joistgate.json"))
        for key in ("brd", "contexts", "adr_dir", "c4", "sql"):
            with self.subTest(key=key):
                partial = dict(config)
                del partial[key]
                self.write("joistgate.json", json.dumps(partial))
                result = run("run", "--config", self.path("joistgate.json"), "--out-dir", "out")
                self.assert_usage_error(result, "missing required artifact paths: " + key)
                self.assertFalse(os.path.exists(self.path("out")))

    def test_documented_repository_root_demo(self):
        skill = (Path(ROOT) / "SKILL.md").read_text(encoding="utf-8")
        command = next(line for line in skill.splitlines() if "--brd docs/demo/" in line)
        launcher, isolated, script, *args = shlex.split(command)
        self.assertEqual((launcher, isolated), ("python3", "-I"))
        self.assertEqual(script, "/opt/skills/joistgate/scripts/joistgate.py")
        self.assertTrue(Path(script.replace("/opt/skills/joistgate", str(ROOT))).samefile(Path(ROOT) / "scripts/joistgate.py"))
        result = run(*args, cwd=REPO)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("GATE_1_BRD: REJECTED", result.stdout)

    def test_documented_flags_match_their_subcommands(self):
        skill = (Path(ROOT) / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`--stamp FILE` with an individual gate", skill)
        self.assertIn("`--rollback FILE` with an individual gate", skill)
        self.assertIn("`run --config joistgate.json --out-dir DIR`", skill)
        help_text = run("run", "--help")
        self.assertEqual(help_text.returncode, 0, help_text.stderr)
        self.assertIn("--out-dir", help_text.stdout)
        self.assertNotIn("--stamp", help_text.stdout)
        self.assertNotIn("--rollback", help_text.stdout)

    def test_generated_launch_kit_and_security_policy_claims(self):
        kit = (Path(REPO) / "docs/launch-kit.md").read_text(encoding="utf-8")
        policy = (Path(REPO) / "SECURITY.md").read_text(encoding="utf-8")
        self.assertIn("Public repository:", kit)
        self.assertNotIn("Use after the repository is public", kit)
        self.assertIn("scans the source for known import and call patterns", policy)
        self.assertIn("The release build writes a `SHA256SUMS` file", policy)
