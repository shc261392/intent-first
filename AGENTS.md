# intent-first for agents

A CLI, six skills and a hook that keep a coding agent on what the human approved: intent → spec → plan → execution. Python 3.11 to 3.15, no dependencies.

## Try it now

No account, network or installation needed. It runs a whole workflow in a temporary folder and prints every command and what it answers:

```shell
python3 examples/demo.py
```

To run the CLI itself from this checkout: `PYTHONPATH=src python3 -m intent_first --help`.

## Use it in a project

```shell
intent-first init --tools claude,codex   # or copilot, cursor, opencode, all, none
intent-first new add-auth                # creates .intent-first/workflows/add-auth/
intent-first status add-auth --json      # current_stage is the stage to work on
```

| Stage | You write | Then, once the human approves in clear words |
| --- | --- | --- |
| intent | `intent.md`: `- G1: outcome, and why` | `intent-first approve ID intent` |
| spec | `spec.md`: `- AC1 (G1): observable statement` | `intent-first approve ID spec` |
| plan | `intent-first graph add ID NODE --covers AC1`; `plan.md`: a `### NODE` step per node, `- AC1: command` under Verification | `intent-first approve ID plan` |
| execution | the code, `intent-first graph set ID NODE complete`; `execution.md`: `- AC1: pass — evidence` | `intent-first approve ID execution` |

For a small change, `intent-first new ID --light` needs one approval before code: only `plan.md` (goals, criteria, approach, verification) and `execution.md`, no graph. See the `intent-light` skill.

Things that are easy to get wrong:

- Run `intent-first check ID STAGE` before you ask for approval: exit status 1 lists what blocks it. Lines that start with `note:` don't block, but tell the human about them.
- Never run `reopen`, `activate`, `deactivate`, `uninstall` or `config set`, and never edit an approved stage file, `state.json` or `report.md`. The hook refuses it; ask the human.
- Project files stay unchanged until the plan is approved. After that, files the plan doesn't name show up in `check` and in the report.
- An agent that `init` has no adapter for connects its hook as `spec/PROTOCOL.md` describes under "Hook contract".

## Work on this repository

- Code: `src/intent_first/` (stdlib only). `guard.py` must stay standalone: it is copied into user projects, so it can't import the package, and its syntax stays compatible with Python 3.9.
- Shipped content: `src/intent_first/assets/` (skills, templates, the AGENTS.md block, the OpenCode plugin). Keep skills tool-neutral and under 500 words each; `tests/test_assets.py` enforces this.
- Protocol changes must update `spec/PROTOCOL.md` and `spec/state.schema.json`.
- `make test` and `make lint`; `make check` before a release.
- Python versions are kept in line by `tests/test_project.py`.
- Releases are manual: bump `__version__` in `src/intent_first/__init__.py`, date the entry in `CHANGELOG.md`, run `make check`, tag, and upload `dist/*` with `gh release create vX.Y.Z dist/*`. `install.sh` needs `SHA256SUMS` in the release. Only do this when a maintainer asks, and don't add a publishing workflow.
