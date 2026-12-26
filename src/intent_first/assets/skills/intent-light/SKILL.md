---
name: intent-light
description: Run a light Intent-First workflow for a small change, with goals, criteria and approach on one page and a single human approval before code. Use for /intent-light <ID>, when the user wants a small change agreed on first, or when a workflow's status shows mode light.
license: MIT
---

# Intent-First: Light

For a small change that still deserves agreement: a few files, one sitting, no design choice that is hard to undo. Shared rules are in the `intent-first` skill. Use the full workflow if the change adds or breaks an interface others depend on, touches security or stored data, or needs work in parallel. Skip the workflow for a fix the user already described completely.

## Agree

1. If the workflow doesn't exist, run `intent-first new <ID> --light`.
2. Read the code you will touch. Then write `.intent-first/workflows/<ID>/plan.md`, one page at most:
   - Goals: `- G1: outcome, and why`, from what the user said; never invent goals
   - Acceptance Criteria: `- AC1 (G1): observable, testable statement`
   - Approach: the files to change and how, plus any choice you made for the user
   - Verification: `- AC1: exact command or check`
   - Open Questions: ask them, one at a time, each with the answer you recommend; must be empty to approve
3. Run `intent-first check <ID> plan` and fix every issue.
4. Show the user the goals, criteria and approach, and ask for approval. Once they approve in clear words, run `intent-first approve <ID> plan`. Project files may be changed from then on.

## Build and prove

1. Implement what the approach says and nothing more. If it can't be followed, or the change turns out bigger than this, stop and tell the user. Record what they approve under `## Deviations` in `execution.md`, or start a full workflow with `intent-first new <name> --parent <ID>`, which the user activates.
2. Run every command under Verification. Fill `## Results` with `- AC1: pass — command and outcome`. A failure stays `fail`; only the human can accept it, as `[APPROVED-DEFER: <name> <date>]`.
3. Run `intent-first check <ID> execution` and fix every issue. If it notes files the plan doesn't name, revert what isn't needed or handle it as a deviation.
4. Ask the user to accept the result. On approval, run `intent-first approve <ID> execution`, which writes `report.md`.
