"""Guard the compatibility caveats and stamp claims from the claims review.

These tests check source claims; they do not establish platform compatibility.
"""
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ClaimAlignment(unittest.TestCase):
    def setUp(self):
        self.skill = (ROOT / "skills/joistgate/SKILL.md").read_text(encoding="utf-8")
        self.product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))

    def test_compatibility_caveats_in_frontmatter_and_workflow(self):
        frontmatter, body = self.skill[4:].split("\n---", 1)
        compatibility = next(line for line in frontmatter.splitlines()
                             if line.startswith("compatibility:"))
        self.assertIn("Python 3.8 compatibility and Windows execution are unverified", compatibility)
        self.assertNotIn("Python 3.8+", compatibility)
        self.assertIn("Windows execution is unverified; a suggested invocation", body)
        self.assertIn("`py -3 -I` (or `python -I`)", body)
        self.assertIn("Python 3.8 compatibility is also unverified", body)
        self.assertIn("Python 3.8 compatibility and Windows execution are unverified",
                      " ".join(self.product["limits"]))

    def test_stamp_claim_has_local_evidence_and_matches_skill(self):
        evidence = self.product["evidence"]["stamp_options"]
        self.assertIn("effective Gate 4 options", evidence["claim"])
        self.assertIn("not the full command-line invocation", evidence["claim"])
        for filename in evidence["files"]:
            self.assertTrue((ROOT / filename).is_file(), filename)
        self.assertIn("records effective Gate 4 options", self.skill)
        self.assertIn("does not record the full command-line invocation", self.skill)
        self.assertNotIn("omits runtime options", self.skill)
        implementation = (ROOT / "skills/joistgate/scripts/common.py").read_text(encoding="utf-8")
        self.assertIn('"options": self.options', implementation.split("def stamp(self):", 1)[1])
        tests = (ROOT / "tests/test_review_fixes.py").read_text(encoding="utf-8")
        self.assertIn("def " + evidence["test"].split(".")[-1] + "(", tests)
        self.assertIn('self.assertEqual(rep.stamp()["options"], expected)', tests)
