"""Light workflows: one page and one approval before code, with the same checks, guard and report."""

from __future__ import annotations

import json
import os
import stat
import unittest

from helpers import ProjectTestCase
from intent_first import guard

PLAN = """# Change: CSV export opens in Excel

## Goals
- G1: Exports open in Excel without a dialog.

## Acceptance Criteria
- AC1 (G1): The CSV export starts with a UTF-8 BOM.

## Approach
Write the BOM in src/export.py.

## Verification
- AC1: `pytest -k bom`

## Open Questions
None
"""
EXECUTION = "# Execution\n\n## Deviations\nNone\n\n## Results\n- AC1: pass — `pytest -k bom` (1 passed)\n"


class LightTest(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.run_cli("init", "--tools", "none")
        self.new_output = self.run_cli("new", "s", "--light")

    def write_ok(self, rel: str) -> str | None:
        return guard.decide({"tool_name": "Write", "tool_input": {"file_path": rel}, "cwd": str(self.root)}, self.root)

    def test_new_creates_two_files_and_names_the_skill(self):
        self.assertEqual(sorted(p.name for p in self.wf_path("s", ".").iterdir()), ["execution.md", "plan.md", "state.json"])
        self.assertIn("intent-light skill", self.new_output)
        self.assertNotIn("⚠", self.new_output)
        self.assertIn("(light) (active)", self.run_cli("status", "s"))
        self.assertIn("intent-light skill", self.run_cli("status", "s"))
        self.assertIn("s (light) (active) — plan", self.run_cli("list"))
        status = json.loads(self.run_cli("status", "s", "--json"))
        self.assertEqual((status["mode"], status["current_stage"], list(status["stages"])), ("light", "plan", ["plan", "execution"]))

    def test_one_approval_unlocks_code_and_one_closes(self):
        self.assertIn("in its plan stage", self.write_ok("src/export.py"))
        self.assertIn("waits for plan approval", self.write_ok(".intent-first/workflows/s/execution.md"))
        self.assertIsNone(self.write_ok(".intent-first/workflows/s/plan.md"))
        self.write_stage("s", "plan", PLAN)
        self.assertIn("intent-light skill", self.run_cli("approve", "s"))
        self.assertIsNone(self.write_ok("src/export.py"))
        self.assertIsNone(self.write_ok(".intent-first/workflows/s/execution.md"))
        self.assertIn("approved and locked", self.write_ok(".intent-first/workflows/s/plan.md"))
        self.assertFalse(os.stat(self.wf_path("s", "plan.md")).st_mode & stat.S_IWUSR)
        self.write_stage("s", "execution", EXECUTION)
        self.assertIn("Workflow complete", self.run_cli("approve", "s"))
        self.assertFalse((self.root / ".intent-first/active").exists())
        report = self.wf_path("s", "report.md").read_text(encoding="utf-8")
        self.assertIn("# CSV export opens in Excel", report)
        self.assertIn("Intent-First light workflow `s`", report)
        self.assertIn("| **G1** Exports open in Excel without a dialog. | AC1 ✅ | met |", report)
        self.assertNotIn("## Work", report)

    def test_empty_template_is_not_approvable(self):
        out = self.run_cli("approve", "s", expect=1)
        for heading in ("Goals", "Acceptance Criteria", "Approach", "Verification"):
            self.assertIn(f"'## {heading}' is empty", out)

    def test_the_thread_is_still_checked(self):
        for old, new, message in (
            ("- G1: Exports", "- Exports", "plan.md: number each goal"),
            ("## Acceptance Criteria", "- G2: Faster.\n\n## Acceptance Criteria", "plan.md: goal G2 has no acceptance criterion"),
            ("AC1 (G1)", "AC1 (G9)", "plan.md: AC1 refers to unknown goal(s) G9"),
            ("- AC1 (G1): The", "- AC1: The", "plan.md: write criteria as"),
            ("- AC1: `pytest", "- `pytest", "does not say how AC1 is proven"),
            ("## Open Questions\nNone", "## Open Questions\n- Which encoding?", "open question"),
        ):
            with self.subTest(message=message):
                self.assertIn(old, PLAN)
                self.write_stage("s", "plan", PLAN.replace(old, new, 1))
                self.assertIn(message, self.run_cli("check", "s", expect=1))
        self.write_stage("s", "plan", PLAN)
        self.assertIn("✓ s/plan", self.run_cli("check", "s"))

    def test_execution_needs_results_and_an_untouched_plan(self):
        self.write_stage("s", "plan", PLAN)
        self.run_cli("approve", "s")
        self.assertIn("'## Results' is empty", self.run_cli("check", "s", expect=1))
        self.write_stage("s", "execution", EXECUTION.replace("pass —", "fail —"))
        self.assertIn("AC1 failed", self.run_cli("check", "s", expect=1))
        self.write_stage("s", "execution", EXECUTION)
        self.write_stage("s", "plan", PLAN + "tampered\n")
        self.assertIn("changed after approval", self.run_cli("approve", "s", expect=1))

    def test_reopen_and_stage_names(self):
        self.write_stage("s", "plan", PLAN)
        self.run_cli("approve", "s", "1")
        self.assertIn("Reopened s: plan", self.run_cli("reopen", "s", "plan"))
        self.assertIn("in its plan stage", self.write_ok("src/export.py"))
        self.assertIn("no stage 'spec'", self.run_cli("approve", "s", "spec", expect=1))
        self.assertIn("Unknown stage 'foo'", self.run_cli("check", "s", "foo", expect=1))

    def test_no_graph(self):
        for args in (["add", "s", "n", "--covers", "AC1"], ["show", "s"], ["ready", "s"]):
            self.assertIn("has no graph", self.run_cli("graph", *args, expect=1))

    def test_full_workflows_stay_full(self):
        self.run_cli("new", "f", "--no-activate")
        self.assertNotIn("mode", self.state("f"))
        self.assertEqual(json.loads(self.run_cli("status", "f", "--json"))["mode"], "full")
        self.assertIn("waits for intent approval", self.write_ok(".intent-first/workflows/f/spec.md"))

    def test_an_outdated_guard_is_reported(self):
        path = self.root / ".intent-first/guard.py"
        path.write_text(path.read_text(encoding="utf-8") + "# older\n", encoding="utf-8")
        self.assertIn("run `intent-first init`", self.run_cli("new", "s2", "--light"))
        self.assertNotIn("⚠", self.run_cli("new", "f2"))


if __name__ == "__main__":
    unittest.main()
