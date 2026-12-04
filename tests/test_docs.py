import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ROOT, SandboxCase  # noqa: E402
import gate1_brd  # noqa: E402
import gate2_ddd  # noqa: E402
import gate3_adr_c4  # noqa: E402
import gate4_data  # noqa: E402

ALL = {}
for mod in (gate1_brd, gate2_ddd, gate3_adr_c4, gate4_data):
    ALL.update(mod.CHECKS)


class DocsStayInSync(unittest.TestCase):
    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            return fh.read()

    def test_gates_doc_lists_exactly_the_implemented_checks(self):
        documented = set(re.findall(r"\bG[1-4]-\d\d\b", self.read("references/gates.md")))
        self.assertEqual(documented, set(ALL))

    def test_every_check_has_a_negative_test(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_gates.py"), encoding="utf-8") as fh:
            tests = fh.read()
        missing = [cid for cid in ALL if cid not in tests]
        self.assertEqual(missing, [], "checks with no test that triggers them: %s" % missing)

    def test_skill_frontmatter_is_valid(self):
        text = self.read("SKILL.md")
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        self.assertTrue(m)
        fm = m.group(1)
        name = re.search(r"^name:\s*(\S+)$", fm, re.M).group(1)
        desc = re.search(r"^description:\s*(.+)$", fm, re.M).group(1)
        self.assertEqual(name, "joistgate")
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(desc), 1024)
        self.assertNotRegex(desc, r"[<>]")
        self.assertLess(text.count("\n"), 500)

    def test_templates_contain_no_prefilled_approval(self):
        for dirpath, _, files in os.walk(ROOT):
            for f in files:
                if f.endswith((".md", ".json")) and "tests" not in dirpath:
                    with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                        body = fh.read()
                    self.assertNotRegex(body, r'status:\s*"?PASSED', f)
                    self.assertNotIn("verified_by", body.replace("verified_by\": \"joistgate", ""), f)


class FormatsDocMatchesCode(SandboxCase):
    def test_snippets_in_formats_doc_use_valid_vocabulary(self):
        import gate2_ddd as g2
        with open(os.path.join(ROOT, "references", "formats.md"), encoding="utf-8") as fh:
            text = fh.read()
        for word in g2.PATTERNS | g2.CLASSES | g2.MECHANISMS:
            self.assertIn(word, text)
        for layer in gate4_data.LAYERS:
            self.assertIn(layer, text)


if __name__ == "__main__":
    unittest.main()
