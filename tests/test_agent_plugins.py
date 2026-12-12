"""Agent Plugins 1.0.0 packaging checks, using only the standard library."""
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import build  # noqa: E402


class AgentPluginsLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="apm-test-", dir=REPO)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name) / "product"
        shutil.copytree(REPO, cls.root, ignore=shutil.ignore_patterns(
            "apm-test-*", ".git", "dist", "__pycache__", "*.pyc"))
        result = cls.run_build()
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        cls.src = build.load_sources(str(cls.root))
        cls.manifest = json.loads((cls.root / "plugin.json").read_text(encoding="utf-8"))

    @classmethod
    def run_build(cls, *args):
        return subprocess.run([sys.executable, "-I", str(cls.root / "tools/build.py"), *args],
                              cwd=cls.root, capture_output=True, text=True, encoding="utf-8")

    def test_apm_root_manifest_exists_after_build(self):
        self.assertTrue((self.root / "plugin.json").is_file())

    def test_apm_manifest_has_only_closed_schema_fields(self):
        allowed = {"$schema", "name", "version", "description", "author", "homepage",
                   "repository", "license", "keywords", "extensions"}
        self.assertLessEqual(set(self.manifest), allowed)
        self.assertEqual(set(self.manifest) - {"repository"},
                         {"$schema", "name", "version", "description", "license", "keywords"})
        self.assertEqual(list(self.manifest)[:6],
                         ["$schema", "name", "version", "description", "license", "keywords"])

    def test_apm_schema_identifier_is_exact(self):
        self.assertEqual(self.manifest["$schema"],
                         "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")

    def test_apm_name_matches_skill_directory_rules(self):
        name = self.manifest["name"]
        self.assertEqual(name, self.src["product"]["name"])
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)
        self.assertEqual([p.name for p in (self.root / "skills").iterdir()], [name])

    def test_apm_version_matches_existing_source_and_changelog(self):
        # product.json has no version: the existing version field is SKILL metadata.
        version = self.manifest["version"]
        self.assertEqual(version, self.src["version"])
        if "version" in self.src["product"]:
            self.assertEqual(version, self.src["product"]["version"])
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, r"(?m)^## \[" + re.escape(version) + r"\]")

    def test_apm_auto_discovered_skill_is_present(self):
        self.assertTrue((self.root / "skills" / self.manifest["name"] / "SKILL.md").is_file())
        self.assertNotIn("skills", self.manifest)

    def test_apm_no_mcp_manifest_is_created(self):
        self.assertFalse((self.root / "mcp.json").exists())

    def test_apm_two_builds_are_byte_identical(self):
        paths = build.generated(self.src)
        before = {p: (self.root / p).read_bytes() for p in paths}
        for _ in range(2):
            result = self.run_build()
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(before, {p: (self.root / p).read_bytes() for p in paths})

    def test_apm_check_detects_modified_root_manifest(self):
        path = self.root / "plugin.json"
        original = path.read_bytes()
        try:
            clean = self.run_build("--check")
            self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
            path.write_bytes(original + b"\n")
            result = self.run_build("--check")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("plugin.json", result.stderr)
            self.assertEqual(path.read_bytes(), original + b"\n")
        finally:
            path.write_bytes(original)

    def test_apm_repository_only_for_real_product_value(self):
        for repo in ("<owner>/joistgate", "", "owner/joistgate", "example/joistgate"):
            src = copy.deepcopy(self.src)
            src["product"]["repo"] = repo
            self.assertNotIn("repository", json.loads(build.gen_agent_plugins_manifest(src)))
        src["product"]["repo"] = "acme/joistgate"
        self.assertEqual(json.loads(build.gen_agent_plugins_manifest(src))["repository"],
                         "https://github.com/acme/joistgate")
        del src["product"]["repo"]
        self.assertNotIn("repository", json.loads(build.gen_agent_plugins_manifest(src)))

    def test_apm_readme_sections_are_inside_generated_markers(self):
        for filename in ("README.md", "README.ar.md"):
            text = (self.root / filename).read_text(encoding="utf-8")
            block = text.split(build.INSTALL_START, 1)[1].split(build.INSTALL_END, 1)[0]
            self.assertEqual(block.count("### Agent Plugins 1.0 layout"), 1)
            self.assertIn("plugin.json", block)
            self.assertIn("mcp.json", block)
            self.assertIn("skills/joistgate/SKILL.md", block)
            if filename == "README.md":
                self.assertIn("To verify discovery, install it in your client", block)
                self.assertNotIn("auto-discovered skill", block)
            else:
                self.assertIn("للتحقق من اكتشاف المهارة", block)
                self.assertNotIn("واكتشاف المهارة تلقائيًا", block)


if __name__ == "__main__":
    unittest.main()
