#!/usr/bin/env python3
"""A whole Intent-First workflow in a temporary folder. No account, network or installation needed.

It plays the agent and the human, and shows what the hook refuses: python3 examples/demo.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
FILES = {
    "intent": "# Intent: Greeting\n\n## Goals\n- G1: The app greets people by name, so it feels personal.\n",
    "spec": """# Spec

## Summary
A command that greets the person it is given.

## Behaviour
It prints `Hello, NAME!`. Without a name it greets the world.

## Interfaces
None

## Decisions
The name is an argument, not a prompt, so that scripts can use it.

## Acceptance Criteria
- AC1 (G1): `greet Ann` prints `Hello, Ann!`.

## Open Questions
None
""",
    "plan": """# Plan

## Approach
One small script.

## Steps
### greet
Create `greet.py`, which reads the name from `sys.argv`.

## Verification
- AC1: `python greet.py Ann`

## Open Questions
None
""",
    "execution": """# Execution

## Progress
- [x] greet: script added

## Deviations
None

## Results
- AC1: pass — `python greet.py Ann` printed `Hello, Ann!`
""",
}


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="intent-first-demo-") as tmp:
        root = Path(tmp).resolve()
        env = {**os.environ, "PYTHONPATH": str(SRC), "PYTHONIOENCODING": "utf-8", "INTENT_FIRST_ROOT": str(root),
               "INTENT_FIRST_USER": "Demo human", "XDG_CONFIG_HOME": str(root / ".config-home")}

        def run(*cmd: str) -> None:
            subprocess.run(cmd, cwd=root, check=True, env=env)

        def cli(*args: str) -> None:
            print(f"\n$ intent-first {' '.join(args)}", flush=True)
            run(sys.executable, "-m", "intent_first", *args)

        def write(rel: str, text: str) -> None:
            """Write a file the way an agent does: ask the hook first."""
            event = json.dumps({"tool_name": "Write", "tool_input": {"file_path": rel}, "cwd": str(root)})
            hook = subprocess.run([sys.executable, str(root / ".intent-first/guard.py")], input=event, env=env,
                                  capture_output=True, text=True, encoding="utf-8")
            print(f"\n[agent writes {rel}] " + (f"BLOCKED {hook.stderr.strip()}" if hook.returncode == 2 else "ok"), flush=True)
            if hook.returncode == 0:
                (root / rel).write_text(text, encoding="utf-8")

        run("git", "init", "-q")
        cli("init", "--tools", "none")
        run("git", "add", "-A")
        run("git", "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid", "-c", "commit.gpgsign=false",
            "commit", "-qm", "Set up")
        cli("new", "greet")
        for stage in ("intent", "spec", "plan"):
            write(f".intent-first/workflows/greet/{stage}.md", FILES[stage])
            if stage == "plan":
                write("greet.py", "too early")
                cli("graph", "add", "greet", "greet", "--covers", "AC1", "--name", "greeting script")
            cli("approve", "greet", stage)
        write(".intent-first/workflows/greet/spec.md", "a different spec")
        write("greet.py", "import sys\nprint(f\"Hello, {(sys.argv[1:] or ['world'])[0]}!\")\n")
        write("extra.py", "# nobody asked for this file\n")
        cli("graph", "set", "greet", "greet", "complete")
        write(".intent-first/workflows/greet/execution.md", FILES["execution"])
        cli("check", "greet", "execution")
        cli("approve", "greet", "execution")
        cli("report", "greet")
        for path in (root / ".intent-first/workflows/greet").iterdir():
            path.chmod(0o644)  # Windows can't delete read-only files
    return 0


if __name__ == "__main__":
    sys.exit(main())
