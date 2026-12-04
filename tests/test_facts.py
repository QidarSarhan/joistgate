"""Every number in product.json `facts` must be true."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from helpers import ROOT  # noqa: E402
REPO = os.path.abspath(os.path.join(HERE, ".."))
import build  # noqa: E402
import gate1_brd, gate2_ddd, gate3_adr_c4, gate4_data  # noqa: E402,F401


def _rd(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class Facts(unittest.TestCase):
    CASE = (os.path.join(ROOT, "scripts", "joistgate.py"), ["gate1", "--brd", "docs/demo/brd-vague.md"], "سريع")
    def test_numbers(self):
        facts = build.load_sources(os.path.join(HERE, ".."))["product"]["facts"]
        mods = (gate1_brd, gate2_ddd, gate3_adr_c4, gate4_data)
        self.assertEqual(facts["gates"]["value"], len(mods))
        self.assertEqual(facts["checks"]["value"], sum(len(m.CHECKS) for m in mods))
        self.assertEqual(facts["dependencies"]["value"], 0)

    def test_per_gate_counts_in_readme(self):
        readme = _rd(os.path.join(HERE, "..", "README.md"))
        for mod, n in zip((gate1_brd, gate2_ddd, gate3_adr_c4, gate4_data), (12, 10, 12, 15)):
            self.assertEqual(len(mod.CHECKS), n)
            self.assertIn("| %d checks |" % n, readme)

    def test_demo_output_is_real(self):
        import subprocess
        repo = os.path.abspath(os.path.join(HERE, ".."))
        out = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "joistgate.py"), "gate1", "--brd", "docs/demo/brd-vague.md"],
                             cwd=repo, capture_output=True, text=True, encoding="utf-8").stdout
        saved = _rd(os.path.join(repo, "docs", "demo", "gate1-output.txt"))
        self.assertEqual(out.replace("\r\n", "\n"), saved)
        readme = _rd(os.path.join(repo, "README.md"))
        for line in readme.split("```text\n")[1].split("```")[0].splitlines():
            self.assertIn(line, saved)


    def test_output_is_utf8_even_when_the_pipe_defaults_to_cp1252(self):
        """Windows pipes default to cp1252 and `-I` ignores PYTHONIOENCODING; Arabic must still come out readable."""
        code = ("import io, runpy, sys\n"
                "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='cp1252')\n"
                "sys.argv = %r\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "sys.stdout.flush()\n")
        import subprocess
        script, args, needle = self.CASE
        out = subprocess.run([sys.executable, "-I", "-c", code % ([script] + args, script)], cwd=REPO,
                             capture_output=True).stdout.decode("utf-8")
        self.assertIn(needle, out)


if __name__ == "__main__":
    unittest.main()
