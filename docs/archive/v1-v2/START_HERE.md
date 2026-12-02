# LoreEngine — Codex development kit
Extract into a new project folder (or merge carefully into an existing repository). Open that folder in Codex. Start with the prompt below. No engine code is included; this is the engineering specification and control system.

## First prompt
Read AGENTS.md, GOALS.md, ARCHITECTURE.md, LICENSE_POLICY.md, ROADMAP.md and TRACKING.md. Inspect the repository. Begin Stage 00 only using docs/stages/00.md. Create the stage plan, run feasibility checks and report evidence. Do not advance without my explicit approval.

## Daily commands (send as natural-language prompts)
- Show status: read the trackers and summarize current stage, tests, blockers and next manual actions.
- Continue current stage: inspect existing work and complete only approved scope.
- Prepare manual tests: give exact launch commands, fixtures, steps and expected results from the current stage.
- Record my manual result: update only the test IDs and outcomes I explicitly provide.
- Review current stage: follow REVIEW.md; fix only approved issues.
- Approve stage NN and start stage MM: verify gates, checkpoint in Git, then begin named stage only.

Use Markdown checkboxes in MANUAL_TESTS.md directly in your IDE or tell Codex your results. Run `python tools/status.py` for a local summary. Trackers are repository files, not dependent on chat history. Commit them with code. No special Codex UI integration is required.
