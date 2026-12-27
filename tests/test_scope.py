"""Files changed outside the approved plan: a note in `check`, and a line in the report."""

from __future__ import annotations

import os
import subprocess
import unittest

from helpers import GOOD, ProjectTestCase, approve_through, complete_nodes
from intent_first import trace


class NamedTest(unittest.TestCase):
    def test_ways_to_name_a_file(self):
        text = "Change `src/app.py`, login.py: and ./web/a.ts. Tests in tests/api/ and docs/*.md (see `my notes.txt`)."
        for path in ("src/app.py", "src/auth/login.py", "web/a.ts", "tests/api/deep/test_x.py", "docs/a.md", "my notes.txt"):
            self.assertTrue(trace.is_named(path, text), path)
        for path in ("app.py", "src/myapp.py", "src/other.py", "tests/web/x.py", "docs/a.rst", "a.t"):
            self.assertFalse(trace.is_named(path, text), path)

    def test_a_bare_star_names_nothing(self):
        self.assertFalse(trace.is_named("src/app.py", "Do * and ** and ."))


class ScopeTest(ProjectTestCase):
    def git(self, *args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                       cwd=self.root, check=True, capture_output=True)

    def write(self, rel: str, text: str = "new\n", age: int = 0) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if age:
            old = path.stat().st_mtime - age
            os.utime(path, (old, old))

    def setUp(self):
        super().setUp()
        for rel in ("app.py", "other.py", "gone.py"):
            self.write(rel, "old\n")
        self.write(".gitignore", "build/\n.intent-first/\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        self.write("scratch.txt", age=3600)  # uncommitted since before the plan
        self.run_cli("new", "w")
        approve_through(self, "w", "plan")  # its plan names app.py

    def test_planned_files_give_no_note(self):
        self.write("app.py")
        self.write("build/out.bin")
        self.assertNotIn("note:", self.run_cli("check", "w", "execution", expect=1))
        report = self.run_cli("report", "w")
        self.assertIn("app.py", report)
        self.assertNotIn("Not named in the plan", report)

    def test_unplanned_files_are_noted_but_do_not_block(self):
        self.write("other.py")
        self.write("src/extra file.py")
        (self.root / "gone.py").unlink()
        complete_nodes(self, "w")
        self.write_stage("w", "execution", GOOD["execution"])
        out = self.run_cli("check", "w", "execution")
        self.assertIn("not named in it: `gone.py`, `other.py`, `src/extra file.py`.", out)
        self.assertNotIn("scratch.txt", out)
        self.assertIn("note: changed since the plan", self.run_cli("approve", "w", "execution"))
        report = self.wf_path("w", "report.md").read_text(encoding="utf-8")
        self.assertIn("New, not in git yet: `scratch.txt`, `src/extra file.py`", report)
        self.assertIn("Not named in the plan or its deviations: `gone.py`, `other.py`, `src/extra file.py`", report)

    def test_committed_changes_and_recorded_deviations(self):
        self.write("other.py")
        self.git("commit", "-qam", "agent commits as it goes")
        self.assertIn("`other.py`", self.run_cli("check", "w", "execution", expect=1))
        self.write_stage("w", "execution", GOOD["execution"].replace(
            "## Deviations\nNone", "## Deviations\n- other.py had to change too (approved by Ann 2026-12-26)"))
        self.assertNotIn("other.py", self.run_cli("check", "w", "execution", expect=1))

    def test_the_guidance_in_a_comment_names_nothing(self):
        self.write("tests/test_login.py")  # an example in the template's comment
        self.write_stage("w", "plan", GOOD["plan"] + "\n<!-- tests/test_login.py -->\n")
        self.assertIn("tests/test_login.py", self.run_cli("check", "w", "execution", expect=1))

    def test_long_lists_are_cut(self):
        for i in range(12):
            self.write(f"gen/{i:02}.txt")
        out = self.run_cli("check", "w", "execution", expect=1)
        self.assertIn("`gen/09.txt` and 2 more", out)
        self.assertNotIn("gen/10.txt", out)

    def test_project_in_a_subfolder_of_the_repository(self):
        sub = self.root / "packages/api"
        sub.mkdir(parents=True)
        os.environ["INTENT_FIRST_ROOT"] = str(sub)
        self.root, top = sub, self.root
        self.addCleanup(setattr, self, "root", top)
        self.run_cli("new", "s")
        approve_through(self, "s", "plan")
        self.write("lib/x.py")
        (top / "other.py").write_text("elsewhere\n", encoding="utf-8")
        out = self.run_cli("check", "s", "execution", expect=1)
        self.assertIn("`lib/x.py`.", out)
        self.assertNotIn("other.py", out)


class NoGitTest(ProjectTestCase):
    def test_no_commit_means_no_note(self):
        self.run_cli("new", "w")
        approve_through(self, "w", "plan")
        (self.root / "x.py").write_text("x\n", encoding="utf-8")
        self.assertNotIn("note:", self.run_cli("check", "w", "execution", expect=1))
        self.assertNotIn("## Changes", self.run_cli("report", "w"))


if __name__ == "__main__":
    unittest.main()
