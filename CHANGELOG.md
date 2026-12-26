# Changelog

## Unreleased

### Breaking

- The CLI needs **Python 3.11 or newer** (3.11 to 3.15 are tested); 3.9 and 3.10 no longer get security fixes. To migrate, run it with a newer Python, for example `uv tool install --python 3.13 git+https://github.com/shc261392/intent-first`, or stay on v3.0.0 and install it with the `install.sh` of the `v3.0.0` tag. Existing workflows and installed projects need no change, and the hook still runs on 3.9.
- Releases are built by hand (`make dist`) and no longer carry build provenance attestations. `SHA256SUMS` stays, and `install.sh` still checks it.

### Added

- **Light workflows** for small changes: `intent-first new ID --light` and the `intent-light` skill. Goals, criteria and approach go on one page with one approval before code, instead of three. Full workflows are unchanged. Run `intent-first init` in a project first: the guard of v3.0.0 blocks an agent from writing a light plan, and the v3.0.0 CLI can't read light workflows.
- `status --json` and `list --json` have a `mode`: `full` or `light`.
- `check ID execution` and the report list files that were changed since the plan was approved but that neither the plan nor a recorded deviation names. This is a note: it doesn't block approval.
- The report lists new files that git doesn't track yet; the diff stat left them out.
- A documented hook contract in `spec/PROTOCOL.md`, so any agent with a pre-tool hook can use the guard.
- `examples/demo.py`, a whole workflow without an account or network, and usage instructions for agents in `AGENTS.md`.

### Changed

- The spec skill asks fewer and better questions: one at a time, only what changes the result, each with a recommended answer.

### Fixed

- Gemini CLI ignored the guard's refusal, because it reads the JSON on stdout before the exit status and found no `decision` there. Run `intent-first init` again to update the guard in your projects.
- Help and package texts still named the Artifacts stage that v3 removed.

## 3.0.0

A rewrite for agents that support Agent Skills and hooks. It is **breaking**: workflow files, commands and install locations all changed.

### Added

- First-class support for **GitHub Copilot, Claude Code, Cursor, OpenAI Codex and OpenCode**, each in its native format: Agent Skills (`SKILL.md`), `AGENTS.md`, and that tool's hooks or plugin.
- **Guard hook** (`.intent-first/guard.py`). It blocks edits to approved stages, writes that skip a stage, deleting workflow folders, code changes before the plan is approved, and agent use of human-only commands. Shell commands are parsed for their write targets, so reads are never blocked.
- `intent-first check`: deterministic readiness checks (required sections, open questions, unapproved `TODO`s, unchecked tasks, graph state), plus SHA-256 integrity of approved stages.
- `approve`, `reopen`, `activate`/`deactivate`, `doctor`, `uninstall`, and `migrate` (v2 → v3).
- `config set strict_approval true`, so that only the human can approve.
- Blocked actions are logged to `.intent-first/audit.log`.
- Tool-neutral protocol spec (`spec/PROTOCOL.md`) and state schema (`spec/state.schema.json`).
- Releases ship a single-file zipapp plus wheel and sdist, with `SHA256SUMS` and build provenance attestations. `install.sh` verifies the checksum.
- CI on Linux, macOS and Windows with Python 3.9 and 3.13.

### Changed

- License: GPL-3.0 → **MIT**.
- **Four stages instead of five:** intent → spec → plan → execution. The artifacts stage is replaced by `report.md`, which the CLI generates when execution is approved (`intent-first report`).
- **Intent mapping is a thread, not a stage.** Goals are `G1…`; spec acceptance criteria `AC1 (G1)` must cover every goal; each graph node `--covers` criteria, and every criterion needs a node and a Verification line; execution records `AC1: pass — evidence`. `check` enforces every link.
- **Spec and plan have separate roles.** The spec covers what and why from outside the code (Summary, Behaviour, Interfaces, Decisions, Acceptance Criteria). The plan covers how and in what order from inside it (Approach, `### <node>` Steps, Verification, Risks). `check` notes file paths in the spec, and requires plan steps to match graph nodes 1:1.
- Workflow files: `s1_intent.md`…`s5_artifacts.md` + `status.yml` + `execution-graph.json` → `intent.md`, `spec.md`, `plan.md`, `execution.md` + one `state.json` (+ generated `report.md`).
- Commands: `/wf-spec` etc. → skills `intent-spec`, `intent-plan`, `intent-execute`, `intent-yolo`, plus the `intent-first` entry skill.
- The LLM's self-scored "70% / 85% confidence" gates are replaced by an `## Open Questions` gate that `check` can verify. YOLO approves only while there are no open questions.
- About 7,500 words of always-loaded rules and prompts → about 110 always-on words plus about 1,900 words of skills that load on demand.
- `install.sh` installs only the CLI, from a pinned release, into `~/.local/bin`. It no longer edits shell profiles or projects.
- `graph update --status X` → `graph set ID NODE X`; `graph add` requires `--covers`; `graph create` is gone (graphs live in `state.json`).

### Removed

- Phase tracking (`phase-update`, `phase-list`): it cost many tool calls and had no enforcement value.
- The `Workflow Auditor` agent, with its hard-coded models. Stage skills now run `intent-first check` and suggest a fresh-subagent review where the tool supports it.
- `status-update`, `lock`/`unlock` (use `approve`/`reopen`), `link`, `spawn` (use `new --parent`), `validate` (use `check`), `implode` (use `uninstall`), `upgrade` (re-run the installer or `uv tool upgrade`), and network version checks.
- Windsurf, Aider, Cline and Antigravity adapters. These tools can still read the `AGENTS.md` block and `.agents/skills/` where they support them.
- The promptfoo config, which only did string matching. It is replaced by unit tests that lint the skills.

### Migrating from v2

```bash
# install v3 (see README), then in each project:
intent-first migrate   # converts workflows; removes wf-* prompts, the auditor agent and v2 rule one-liners
intent-first init      # installs v3 skills, AGENTS.md block and hooks
```

A v2 `intent-first upgrade` now installs a stub that prints these steps.

`migrate` keeps stage approvals that are contiguous from intent (v2 `locked`/`approved`/`complete`), re-hashes those files, and carries over graph nodes and parent/child links. `s5_artifacts.md` is kept as `v2-artifacts.md`. Migrated content won't have goal and criterion IDs, so stages that are still open must adopt the v3 templates before they can be approved.
