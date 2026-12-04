import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.join(REPO, "skills", "joistgate")
SCRIPTS = os.path.join(ROOT, "scripts")
EXAMPLE = os.path.join(ROOT, "examples", "booknook")
sys.path.insert(0, SCRIPTS)

import gate1_brd  # noqa: E402
import gate2_ddd  # noqa: E402
import gate3_adr_c4  # noqa: E402
import gate4_data  # noqa: E402


class SandboxCase(unittest.TestCase):
    """Each test gets a private copy of the passing example and breaks it on purpose."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="joistgate_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.root = os.path.join(self.dir, "ex")
        shutil.copytree(EXAMPLE, self.root)

    def path(self, rel):
        return os.path.join(self.root, rel)

    def read(self, rel):
        with open(self.path(rel), encoding="utf-8") as fh:
            return fh.read()

    def write(self, rel, text):
        with open(self.path(rel), "w", encoding="utf-8") as fh:
            fh.write(text)

    def edit(self, rel, old, new, count=-1):
        text = self.read(rel)
        self.assertIn(old, text, "mutation target missing in %s: %r" % (rel, old[:50]))
        self.write(rel, text.replace(old, new, count))

    def edit_regex(self, rel, pattern, new, flags=re.S):
        text = self.read(rel)
        out, n = re.subn(pattern, new, text, flags=flags)
        self.assertGreater(n, 0, "regex mutation matched nothing: %s" % pattern)
        self.write(rel, out)

    # gate shortcuts on the sandbox copy
    def g1(self):
        return gate1_brd.check(self.path("brd.md"))

    def g2(self):
        return gate2_ddd.check(self.path("contexts.json"))

    def g3(self):
        return gate3_adr_c4.check(self.path("adr"), self.path("c4.md"))

    def g4(self, **kw):
        return gate4_data.check(self.path("schema.sql"), self.path("erd.md"), self.path("backlog.json"), **kw)

    def ids(self, rep, severity="error"):
        return {f["id"] for f in rep.findings if f["severity"] == severity}

    def assertRejects(self, rep, cid):
        self.assertIn(cid, self.ids(rep), "expected error %s, got %s" % (cid, rep.text()))
        self.assertEqual(rep.status, "REJECTED")
