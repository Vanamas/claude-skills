#!/usr/bin/env python3
"""End-to-end checks of worktrees.py on a throwaway repository.

Run from the repo root: python3 -m unittest discover -s plugins/worktree-cleanup/tests
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "skills" / "worktree-cleanup" / "scripts" / "worktrees.py"


class WorktreesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="wt-test-")))
        subprocess.run([HERE / "make_fixture.sh", cls.tmp], check=True)
        cls.repo = cls.tmp / "repo"
        cls.prs = cls.tmp / "prs.json"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def tool(self, *args, cwd=None):
        return subprocess.run(["python3", SCRIPT, *map(str, args)], cwd=cwd or self.repo,
                              capture_output=True, text=True, check=True).stdout

    def report(self, *extra):
        out = self.tmp / "report.json"
        self.tool("report", "--no-fetch", "--prs-json", self.prs, "--json-out", out, *extra)
        return json.loads(out.read_text()), out

    def test_classification(self):
        report, _ = self.report()
        got = {w["name"]: w["status"] for w in report["worktrees"]}
        expected = {
            "repo": "keep", "merged-real": "safe", "squashed-pr": "safe", "big-merged": "safe",
            "old-merged": "safe", "same-secret": "safe", "agent-detached-clean": "safe",
            "dirty-merged": "review", "untracked-merged": "review", "ignored-notes": "review",
            "other-secret": "review", "unpushed": "review", "pushed-unmerged": "review",
            "closed-pr": "review", "detached-work": "review", "open-pr": "keep", "locked-one": "keep",
            "recent": "keep", "gone-dir": "stale-entry",
        }
        self.assertEqual(expected, got)

    def test_reasons_name_the_risk(self):
        report, _ = self.report()
        by_name = {w["name"]: " ".join(w["reasons"]) for w in report["worktrees"]}
        self.assertIn("notes/", by_name["ignored-notes"])
        self.assertIn("app.secret", by_name["other-secret"])
        self.assertIn("only locally", by_name["unpushed"])
        self.assertIn("PR #4", by_name["closed-pr"])
        self.assertIn("detached", by_name["detached-work"])

    def test_extras_are_found(self):
        report, _ = self.report()
        self.assertEqual(["orphan-dir"], [Path(o["path"]).name for o in report["orphans"]])
        branches = {b["name"] for b in report["merged_branches"]}
        self.assertLessEqual({"merged-no-worktree", "squashed-no-worktree"}, branches)
        self.assertNotIn("unmerged-no-worktree", branches)
        big = next(w for w in report["worktrees"] if w["name"] == "open-pr")
        self.assertGreater(big["regenerable_kb"], 20000)

    def test_dry_run_changes_nothing(self):
        listing = ["git", "-C", self.repo, "worktree", "list"]
        before = subprocess.run(listing, capture_output=True, text=True).stdout
        _, path = self.report()
        out = self.tool("remove", "--report", path, "--all-safe", "--prs-json", self.prs, "--dry-run")
        self.assertIn("Would move", out)
        self.assertEqual(before, subprocess.run(listing, capture_output=True, text=True).stdout)

    def test_review_needs_explicit_consent_and_keep_is_refused(self):
        report, path = self.report()
        ids = {w["name"]: w["id"] for w in report["worktrees"]}
        wanted = f"{ids['dirty-merged']},{ids['open-pr']},{ids['repo']}"
        base = ("remove", "--report", path, "--ids", wanted, "--prs-json", self.prs, "--dry-run")
        self.assertIn("Would move 0", self.tool(*base))
        out = self.tool(*base, "--allow-review")
        self.assertIn("Would move 1", out)
        self.assertIn("dirty-merged", out)

    def test_current_worktree_is_kept_and_main_is_not_called_current(self):
        out = self.tmp / "from-wt.json"
        self.tool("report", "--no-fetch", "--prs-json", self.prs, "--json-out", out,
                  cwd=self.repo / ".claude/worktrees/merged-real")
        by_name = {w["name"]: w for w in json.loads(out.read_text())["worktrees"]}
        self.assertEqual("keep", by_name["merged-real"]["status"])
        self.assertNotIn("this session runs here", by_name["repo"]["reasons"])

    def test_running_session_keeps_it(self):
        sessions = self.tmp / "sessions.json"
        path = str(self.repo / ".claude/worktrees/old-merged")
        sessions.write_text(json.dumps([{"cwd": path, "isRunning": True, "lastActivityAt": "2020-01-01T00:00:00Z"}]))
        report, _ = self.report("--sessions", sessions)
        self.assertEqual("keep", next(w for w in report["worktrees"] if w["name"] == "old-merged")["status"])

    def test_forgotten_work_is_flagged_whatever_its_group(self):
        report, _ = self.report()
        flagged = {w["name"] for w in report["worktrees"] if w.get("forgotten")}
        self.assertEqual({"open-pr", "closed-pr", "unpushed", "pushed-unmerged", "detached-work",
                          "dirty-merged", "untracked-merged"}, flagged)

    def test_biggest_table_says_what_it_is_and_in_what_state(self):
        report, _ = self.report()
        by_name = {w["name"]: w for w in report["worktrees"]}
        self.assertEqual("open-pr", by_name["open-pr"]["about"])
        self.assertIn("PR #3 open", by_name["open-pr"]["state"])
        self.assertIn("no commits of its own", by_name["big-merged"]["state"])
        self.assertIn("work landed", by_name["squashed-pr"]["state"])
        self.assertIn("1 uncommitted", by_name["dirty-merged"]["state"])
        self.assertGreater(by_name["open-pr"]["age_days"], -1)
        out = self.tool("report", "--no-fetch", "--prs-json", self.prs)
        self.assertIn("## Biggest", out)
        self.assertIn("## Possibly forgotten", out)

    def test_session_title_is_the_topic(self):
        sessions = self.tmp / "titled.json"
        path = str(self.repo / ".claude/worktrees/big-merged")
        sessions.write_text(json.dumps([{"cwd": path, "title": "Build cache spike", "isRunning": False,
                                         "lastActivityAt": "2020-01-01T00:00:00Z"}]))
        report, _ = self.report("--sessions", sessions)
        self.assertEqual("Build cache spike", next(w for w in report["worktrees"] if w["name"] == "big-merged")["about"])

    def test_report_of_another_repo_is_refused(self):
        _, path = self.report()
        other = self.tmp / "other"
        subprocess.run(["git", "init", "-q", other], check=True)
        done = subprocess.run(["python3", SCRIPT, "remove", "--report", path, "--all-safe", "--dry-run"],
                              cwd=other, capture_output=True, text=True)
        self.assertNotEqual(0, done.returncode)
        self.assertIn("not the repo in this directory", done.stderr)

    def test_removal_goes_to_trash_and_rescues_detached_commits(self):
        tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="wt-rm-")))
        trash = tmp / "trash"
        trash.mkdir()
        env = {**os.environ, "WORKTREE_CLEANUP_TRASH": str(trash)}

        def git(*args):
            return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()

        def tool(*args):
            return subprocess.run(["python3", SCRIPT, *map(str, args)], cwd=repo, env=env,
                                  capture_output=True, text=True, check=True).stdout

        try:
            subprocess.run([HERE / "make_fixture.sh", tmp], check=True)
            repo, prs, out = tmp / "repo", tmp / "prs.json", tmp / "r.json"
            tool("report", "--no-fetch", "--prs-json", prs, "--json-out", out)
            ids = {w["name"]: w["id"] for w in json.loads(out.read_text())["worktrees"]}
            head = git("-C", ".claude/worktrees/detached-work", "rev-parse", "HEAD")
            wanted = f"{ids['merged-real']},{ids['detached-work']},{ids['squashed-pr']},{ids['dirty-merged']}"
            printed = tool("remove", "--report", out, "--ids", wanted, "--prs-json", prs, "--allow-review", "--delete-branch")
            self.assertIn("Moved 4", printed)
            self.assertNotIn("merged-real", git("worktree", "list"))
            self.assertEqual(head, git("rev-parse", "refs/worktree-rescue/detached-work"))
            branches = git("branch", "--list")
            self.assertNotIn("merged-real", branches)
            self.assertIn("unpushed", branches)
            kept = next(trash.glob("dirty-merged-*")) / "a.txt"
            self.assertIn("x", kept.read_text(), "uncommitted work must survive in the Trash")
            self.assertTrue((repo / ".git/worktree-cleanup.log").exists())

            before = next(w for w in json.loads(out.read_text())["worktrees"] if w["name"] == "open-pr")
            self.assertGreater(before["regenerable_kb"], 0)
            tool("slim", "--report", out, "--ids", ids["open-pr"], "--prs-json", prs)
            self.assertFalse((repo / ".claude/worktrees/open-pr/build").exists())
            self.assertTrue((repo / ".claude/worktrees/open-pr/open-pr.txt").exists())
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
