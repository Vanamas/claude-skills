import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent.parent / "skills" / "context-diet" / "scripts"))

import measure  # noqa: E402


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class GlobTest(unittest.TestCase):
    def test_double_star_matches_any_depth(self):
        self.assertTrue(measure.matches_any(["src/**/*.ts"], ["src/a.ts"]))
        self.assertTrue(measure.matches_any(["src/**/*.ts"], ["src/x/y/a.ts"]))

    def test_single_star_stays_in_one_directory(self):
        self.assertFalse(measure.matches_any(["src/*.ts"], ["src/x/a.ts"]))

    def test_braces_expand(self):
        self.assertTrue(measure.matches_any(["src/*.{ts,kt}"], ["src/a.kt"]))


class FrontmatterTest(unittest.TestCase):
    def test_paths_as_list_and_as_inline_value(self):
        self.assertEqual(measure.path_globs('paths:\n  - "a/**"\n  - b/*'), ["a/**", "b/*"])
        self.assertEqual(measure.path_globs("paths: a/**"), ["a/**"])

    def test_no_paths_key(self):
        self.assertIsNone(measure.path_globs("globs: a/**"))


class MeasureTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "home" / ".claude"
        self.home.mkdir(parents=True)
        self.repo = Path(temp.name).resolve() / "repo"
        self.memory = self.home / "MEMORY.md"
        write(self.repo / "src" / "a.ts", "a\n")
        write(self.repo / "src" / "CLAUDE.md", "nested\n")
        write(self.repo / "CLAUDE.md", "see @docs/extra.md but not `@code/span.md`\n")
        write(self.repo / "docs" / "extra.md", "extra\n")
        write(self.repo / ".claude" / "rules" / "wrong-key.md", "---\nglobs: src/**\n---\nx\n")
        write(self.repo / ".claude" / "rules" / "dead.md", "---\npaths: nope/**\n---\nx\n")
        write(self.repo / ".claude" / "rules" / "fine.md", "---\npaths: src/**\n---\nx\n")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True)

    def run_measure(self):
        out = io.StringIO()
        with mock.patch.object(measure, "HOME", self.home), \
                mock.patch.object(measure, "MANAGED", []), \
                mock.patch.object(measure, "memory_file", lambda root: self.memory), \
                contextlib.redirect_stdout(out):
            measure.measure(self.repo)
        return out.getvalue()

    def line(self, output, name):
        return next(l for l in output.splitlines() if l.rstrip().split("  <-")[0].endswith(name))

    def test_scopes(self):
        output = self.run_measure()
        self.assertIn("always", self.line(output, "repo/CLAUDE.md"))
        self.assertIn("always", self.line(output, "docs/extra.md"))
        self.assertIn("path-scoped", self.line(output, "fine.md"))
        self.assertIn("on demand", self.line(output, "src/CLAUDE.md"))
        self.assertNotIn("span.md", output)

    def test_flags(self):
        output = self.run_measure()
        self.assertIn("`globs:` is ignored", self.line(output, "wrong-key.md"))
        self.assertIn("always", self.line(output, "wrong-key.md"))
        self.assertIn("matches no tracked file", self.line(output, "dead.md"))
        self.assertNotIn("<-", self.line(output, "fine.md"))

    def test_memory_counts_only_what_loads(self):
        lines = "".join(f"{i}\n" for i in range(300))
        self.memory.write_text(lines, encoding="utf-8")
        row = self.line(self.run_measure(), "MEMORY.md")
        expected = len("".join(f"{i}\n" for i in range(measure.MEMORY_MAX_LINES)))
        self.assertTrue(row.strip().startswith(str(expected)))
        self.assertIn("cut off", row)

    def test_html_comments_cost_nothing(self):
        self.assertEqual(measure.loaded_bytes("a\n<!-- note -->\nb\n"), len("a\n\nb\n"))


if __name__ == "__main__":
    unittest.main()
