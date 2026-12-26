"""Keep the settings, the documents and the examples of the repository in line with each other."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from helpers import SRC  # noqa: F401  (puts src on the path)
from intent_first import __version__

ROOT = Path(__file__).resolve().parent.parent
SUPPORTED = ["3.11", "3.12", "3.13", "3.14", "3.15"]


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class ProjectFilesTest(unittest.TestCase):
    def test_python_versions_agree(self):
        config = tomllib.loads(text("pyproject.toml"))
        prefix = "Programming Language :: Python :: 3."
        self.assertEqual([c.split(" :: ")[-1] for c in config["project"]["classifiers"] if c.startswith(prefix)], SUPPORTED)
        self.assertEqual(config["project"]["requires-python"], f">={SUPPORTED[0]}")
        self.assertEqual(config["project"]["dependencies"], [])
        self.assertEqual(config["tool"]["ruff"]["target-version"], "py311")
        self.assertIn("sys.version_info < (3, 11)", text("install.sh"))
        line = re.search(r"^Requires Python (.*?)\.\s", text("README.md"), re.M)
        self.assertEqual(re.findall(r"3\.\d+", line.group(1)), SUPPORTED)
        self.assertEqual(re.search(r"^PYTHONS = (.*)$", text("Makefile"), re.M).group(1).split(), SUPPORTED)

    def test_ci_is_one_quick_check(self):
        self.assertEqual([p.name for p in (ROOT / ".github/workflows").iterdir()], ["ci.yml"])
        ci = text(".github/workflows/ci.yml")
        self.assertEqual(re.findall(r"timeout-minutes: (\d+)", ci), ["2"])
        self.assertEqual(set(re.findall(r'python: "([\d.]+)"', ci)), {SUPPORTED[0], SUPPORTED[-1]})
        self.assertNotIn("secrets.", ci)
        self.assertNotIn("write", ci)

    def test_dependabot_groups_the_actions(self):
        config = text(".github/dependabot.yml")
        self.assertEqual(re.findall(r"package-ecosystem: (\S+)", config), ["github-actions"])
        self.assertIn("groups:", config)

    def test_changelog_has_the_current_version(self):
        self.assertIn(f"## {__version__}\n", text("CHANGELOG.md"))

    def test_guard_syntax_works_on_python_3_9(self):
        """The hook runs on the project's python3; a syntax error there would silently switch it off."""
        ast.parse(text("src/intent_first/guard.py"), feature_version=(3, 9))
        self.assertIn("from __future__ import annotations", text("src/intent_first/guard.py"))


class DocumentsTest(unittest.TestCase):
    def test_claude_reads_agents_md(self):
        self.assertEqual(text("CLAUDE.md").strip(), "@AGENTS.md")

    def test_documented_commands_exist(self):
        from intent_first import cli
        commands = set(cli.build_parser()._subparsers._group_actions[0].choices)  # type: ignore[union-attr]
        for rel in ("AGENTS.md", "README.md", "spec/PROTOCOL.md"):
            for cmd in re.findall(r"^intent-first ([a-z]+)|`intent-first ([a-z]+)", text(rel), re.M):
                self.assertIn(cmd[0] or cmd[1], commands, rel)

    def test_relative_links_exist(self):
        for rel in ("README.md", "AGENTS.md", "spec/PROTOCOL.md", "WHY_NOT_XXX.md"):
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", text(rel)):
                self.assertTrue((ROOT / rel).parent.joinpath(link).exists(), f"{rel}: {link}")

    def test_demo_runs(self):
        r = subprocess.run([sys.executable, str(ROOT / "examples/demo.py")], capture_output=True, text=True,
                           encoding="utf-8", timeout=100)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"writes greet\.py\] BLOCKED .*until the plan is approved")
        self.assertRegex(r.stdout, r"writes greet\.py\] ok")
        self.assertRegex(r.stdout, r"spec\.md\] BLOCKED .*approved and locked")
        self.assertIn("Not named in the plan or its deviations: `extra.py`", r.stdout)
        self.assertIn("| AC1 ✅ | met |", r.stdout)


class ChecksumsTest(unittest.TestCase):
    def test_format_is_what_install_sh_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            pyz = Path(tmp) / "intent-first.pyz"
            pyz.write_bytes(b"zip")
            (Path(tmp) / "notes.txt").write_text("not a release file")
            subprocess.run([sys.executable, str(ROOT / "scripts/checksums.py"), tmp], check=True, capture_output=True)
            lines = (Path(tmp) / "SHA256SUMS").read_text().splitlines()
            self.assertEqual([line.split() for line in lines], [[hashlib.sha256(b"zip").hexdigest(), "intent-first.pyz"]])


class HookExampleTest(unittest.TestCase):
    def test_gemini_example_is_valid_json_and_matches_the_write_tools(self):
        block = re.search(r"```json\n(.*?)```", text("spec/PROTOCOL.md").split("## Hook contract")[1], re.S).group(1)
        hook = json.loads(block)["hooks"]["BeforeTool"][0]
        for tool in ("write_file", "replace", "run_shell_command"):
            self.assertRegex(tool, f"^({hook['matcher']})$")
        self.assertIn(".intent-first/guard.py", hook["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
