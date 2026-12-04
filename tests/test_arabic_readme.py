"""Arabic installation prose must preserve the English instructions' literals."""
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import build


class ArabicReadmeTest(unittest.TestCase):
    def test_installation_literals_and_arabic_prose(self):
        src = build.load_sources(REPO)
        en = build.gen_install_block(src)
        ar = build.gen_install_block(src, "ar")
        self.assertEqual(re.findall(r"`([^`]+)`", en),
                         re.findall(r"`([^`]+)`", ar))
        # Every instruction row and prose paragraph needs Arabic prose;
        # Latin product names, paths and commands remain permitted.
        for line in ar.splitlines():
            if not line or line.startswith(("<!--", "|---")):
                continue
            if line.startswith("| "):
                line = line.split("|")[2]
                if re.fullmatch(r"\s*`[^`]+`\s*", line):
                    continue
            self.assertRegex(line, r"[\u0621-\u064a]")

    def test_template_is_used_for_arabic_readme(self):
        src = build.load_sources(REPO)
        with open(os.path.join(REPO, "docs", "README.ar.md.in"), encoding="utf-8") as fh:
            template = fh.read()
        self.assertEqual(build.generated(src)["README.ar.md"].decode("utf-8"),
                         build.render_readme(src, template, "ar"))
