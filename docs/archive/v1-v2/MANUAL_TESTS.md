# Manual acceptance — user-owned
Mark checks only after personal testing. Record actual result, OS, date, evidence and feedback. Codex may transcribe only explicit user results.

## Version 2 editor package

See the [v2 editor package guide](docs/stages/24-release-manual.md) for prerequisites, launch commands, fixture, steps and expected results. M24-R1 through M24-R4 have no reported manual outcome yet.

## Stage 00 — Architecture and feasibility

See the [Stage 00 setup, fixtures, steps and expected results](docs/stages/00-manual.md).

- [x] M00-01 — Launch native window and embedded viewport. | Actual: pass | Evidence: User reported both windows opened and rendered the card on Windows, 2026-11-29. Screenshots 1 and 2.
- [x] M00-02 — resize, focus and close. | Actual: pass | Evidence: User confirmed all M00-02 steps worked with the Qt offscreen viewport on Windows, 2026-11-29. Terminal reported a framebuffer format warning.
- [x] M00-03 — launch packaged sample from clean directory. | Actual: pass | Evidence: User reported successful launch from the copied sample in PowerShell and File Explorer on the same Windows machine. Space, Escape, resize and title-bar close worked, 2026-11-29.
- [x] M00-04 — review architecture and licensing decisions. | Actual: pass | Evidence: User confirmed review and passed the check on 2026-11-29.

M00-02 first retest, 2026-11-29: Escape and single-click focus transfer worked. Enlarging the native-child Qt window still made the card disappear.

M00-02 second retest, 2026-11-29: Native-child enlargement produced black stripes, clipping and repeated text-field fragments across the host. User screenshot confirms the corruption.

Approval: approved by the user on 2026-11-29.
Feedback: —

## Stage 01 — Core runtime

See the [Stage 01 manual test guide](docs/stages/01-manual.md).

- [x] M01-01 — Launch cube/ground demo. | Actual: pass | Evidence: User confirmed the window opened, the cube dropped, and the demo continued to work when resized on Windows, 2026-11-29.
- [x] M01-02 — move camera. | Actual: pass | Evidence: User confirmed the camera controls worked as expected, 2026-11-29.
- [x] M01-03 — observe falling object and collision. | Actual: pass | Evidence: User confirmed the falling cube and collision check worked as expected, 2026-11-29.
- [x] M01-04 — close and relaunch without errors. | Actual: pass | Evidence: User confirmed close and relaunch worked and control returned to the terminal, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: —

## Stage 02 — Visual editor

See the [Stage 02 manual test guide](docs/stages/02-manual.md).

- [x] M02-01 — Select cube in viewport and hierarchy. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M02-02 — move/rotate/scale. | Actual: pass | Evidence: User confirmed the tools worked and could no longer reproduce the rapid middle-drag crash after the readback change on Windows, 2026-11-29.
- [x] M02-03 — undo/redo. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M02-04 — resize. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M02-05 — play and stop. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M02-06 — confirm original scene unchanged. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: —

## Stage 03 — Assets and projects

See the [Stage 03 manual test guide](docs/stages/03-manual.md).

- [x] M03-01 — Import licensed GLB, place two instances, edit material, save, close, reopen. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M03-02 — move project directory and reopen. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M03-03 — verify missing asset warning. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: User confirmed automatic last-project reopening worked on Windows.

## Stage 04 — Python SDK

See the [Stage 04 manual test guide](docs/stages/04-manual.md).

- [x] M04-01 — Attach rotation script. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M04-02 — change speed in inspector. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M04-03 — play. | Actual: pass | Evidence: User observed the cube land and continue rotating under script control on Windows, 2026-11-29.
- [x] M04-04 — introduce syntax error and confirm useful diagnostics. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M04-05 — fix and replay. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: —

## Stage 05 — First-person gameplay

See the [Stage 05 manual test guide](docs/stages/05-manual.md).

- [x] M05-01 — Walk around room. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M05-02 — verify walls block movement. | Actual: pass | Evidence: User confirmed walls stopped movement and reported visual clipping at contact distance on Windows, 2026-11-29.
- [x] M05-03 — collect key. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M05-04 — unlock door. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M05-05 — read note. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M05-06 — toggle flashlight. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M05-07 — pause/resume. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: —

Close-up visual retest passed on Windows, 2026-11-29. The user could no longer see through the wall and reported that the rest of the demo still worked. Audio was included in the manual procedure, but the user did not separately report whether they heard the cues.

## Stage 06 — Narrative runtime

See the [Stage 06 manual test guide](docs/stages/06-manual.md).

- [x] M06-01 — Play two branches to distinct endings. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M06-02 — save and resume. | Actual: pass | Evidence: User confirmed on Windows, 2026-11-29.
- [x] M06-03 — verify objective updates and missing-reference warnings. | Actual: pass | Evidence: User confirmed the valid objective sequence and pasted the expected broken-graph diagnostic naming find_key and missing_node on Windows, 2026-11-29.

Approval: approved by the user on 2026-11-29.
Feedback: —

## Stage 07 — Local AI agent

See the [Stage 07 manual test guide](docs/stages/07-manual.md).

- [x] M07-01 — Select door and request key-dependent behavior. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M07-02 — review diff. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M07-03 — approve. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M07-04 — playtest. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M07-05 — undo. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M07-06 — verify editor remains responsive and game runs with model stopped. | Actual: pass | Evidence: user confirmed 2026-11-30

Approval: approved by user on 2026-11-30
Feedback: User reported all six Stage 07 manual tests passed after the Ollama warm-up update.

## Stage 08 — Advanced authoring

See the [Stage 08 manual test guide](docs/stages/08-manual.md).

- [x] M08-01 — Connect story nodes. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-02 — inspect live story flags. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-03 — apply atmosphere preset and undo. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-04 — verify broken links highlighted. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-05 — Find entities by component. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-06 — Edit and persist dialogue and objectives. | Actual: pass | Evidence: user confirmed 2026-11-29
- [x] M08-07 — Author, preview and play a cinematic sequence. | Actual: pass | Evidence: user confirmed 2026-11-29

Approval: approved by user on 2026-11-29
Feedback: User reported all seven Stage 08 manual tests passed.

## Stage 09 — Standalone export

See the [Stage 09 manual test guide](docs/stages/09-manual.md).

- [x] M09-01 — Export demo. | Actual: pass | Evidence: user confirmed export and supplied the build log
- [x] M09-02 — close editor and stop LLM. | Actual: pass | Evidence: user confirmed standalone launch and audible interaction cues in both the rebuilt `export-audio-retest` and a fresh `export-02`.
- [x] M09-03 — launch build on clean target machine without Python installed. | Actual: pass | Evidence: user confirmed smooth standalone launch and play on their Windows VM, with audible sound.
- [x] M09-04 — play through and verify notices. | Actual: pass | Evidence: user explicitly passed the full check and reported playing both endings on the VM.

Approval: user approved Stage 09 testing on 2026-11-30. Prashik separately approved the exact final candidate as publisher and confirmed he has the rights to publish it.
Feedback: User reported smooth VM gameplay, audible sound and both endings working.

Release candidate VM retest: **pass**. The user confirmed that the `final` system-runtime export worked on their Windows VM after the prerequisite follow-up.

## Stage 10 — Demo and release

See the [Stage 10 manual test guide](docs/stages/10-manual.md).

- [x] M10-01 — Create scene in editor. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed
- [x] M10-02 — generate behavior with real AI. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed
- [x] M10-03 — approve and play. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed
- [x] M10-04 — export. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed
- [x] M10-05 — play standalone. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed
- [x] M10-06 — record actual results and known limitations. | Actual: pass | Evidence: user confirmed all Stage 10 manual checks passed

Approval: approved by the user. Stage 10 completes the LoreEngine Version 1 baseline.
Feedback: User confirmed all six tests passed and explicitly approved Stage 10 after reviewing the skipped-test findings.

## Stage 11 — Editor appearance and preferences

See the [Stage 11 manual test guide](docs/stages/11-manual.md).

- [x] M11-01 — Theme and toolbar. | Actual: pass | Evidence: user confirmed all four checks passed before the dark palette revision
- [x] M11-02 — Branding. | Actual: pass | Evidence: user confirmed all four checks passed
- [x] M11-03 — Preferences. | Actual: pass | Evidence: user confirmed all four checks passed
- [x] M11-04 — About and licensing. | Actual: pass | Evidence: user confirmed all four checks passed
- [x] M11-05 — Revised dark palette. | Actual: pass | Evidence: user explicitly accepted the revision and requested Stage 11 closure

Approval (2026-11-30): "With this you can close the stage 11."
Feedback: The user confirmed all four original checks passed and accepted the charcoal and gray dark theme revision.

## Stage 12 — Project names and named Windows exports

See the [Stage 12 manual guide](docs/stages/12-manual.md).

- [x] M12-01 — Create and reject duplicates. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M12-02 — Rename and reopen. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M12-03 — Name and launch an export. | Actual: pass | Evidence: user confirmed the retest passed 2026-11-30
- [x] M12-04 — Export with a custom game icon and verify the default. | Actual: pass | Evidence: user confirmed 2026-11-30

Approval (2026-11-30): "test 4 is passed, and with this this is also approved"

## Stage 13 — Nested hierarchy and reusable asset packages

See the [Stage 13 manual guide](docs/stages/13-manual.md).

- [x] M13-01 — Nested hierarchy. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M13-02 — Reuse inside a project. | Actual: pass | Evidence: user confirmed 2026-11-30
- [x] M13-03 — Transfer between projects. | Actual: pass | Evidence: user confirmed 2026-11-30 that the unified picker imported the GLB fixture and previously confirmed the other transfer steps.

Approval (2026-11-30): "stage 13 is also approved"

## Stage 14 — Project settings and music authoring

See the [Stage 14 manual guide](docs/stages/14-manual.md).

- [x] M14-01 — Project settings persistence. | Actual: pass | Evidence: user confirmed 2026-12-01.
- [x] M14-02 — Music import and reviewed playback. | Actual: pass on retest | Evidence: user confirmed all Stage 14 checks passed after the Pause and Resume fix, 2026-12-01.
- [x] M14-03 — Initial settings and rename. | Actual: pass | Evidence: user confirmed all Stage 14 checks passed, 2026-12-01.

Approval (2026-12-01): User approved Stage 14 conditional on the later plan covering fullscreen by default and player-selectable resolution within an authored maximum. Stage 17 covers this behavior.

## Stage 15 — Authored scenes and single-window loading

See the [Stage 15 manual guide](docs/stages/15-manual.md).

- [x] M15-01 — Edit both demo rooms. | Actual: pass | Evidence: user confirmed on Windows, 2026-12-01.
- [x] M15-02 — Load and transition in one window. | Actual: pass on retest | Evidence: user confirmed on Windows after reporting the F9 save and final export rename issues, 2026-12-01.
- [x] M15-03 — Handle transition failure. | Actual: pass | Evidence: user confirmed on Windows, 2026-12-01.

Approval (2026-12-01): "also I approve this stage"

## Stage 16 — Game menus, openings and save slots

See the [Stage 16 manual guide](docs/stages/16-manual.md).

- [x] M16-01 — Author and preview game screens. | Actual: pass | Evidence: user confirmed 2026-12-01.
- [x] M16-02 — Save, autosave and reload. | Actual: pass | Evidence: user confirmed 2026-12-01.
- [x] M16-03 — Navigate and quit. | Actual: pass | Evidence: user confirmed 2026-12-01.

Approval (2026-12-01): "all the test are passed, from the stage 16, i approve this stage"

## Stage 17 — In-game display, audio and controls

See the [Stage 17 manual guide](docs/stages/17-manual.md).

- [x] M17-01 — Fullscreen and resolution recovery. | Actual: pass | Evidence: user confirmed.
- [x] M17-02 — Audio and input controls. | Actual: pass | Evidence: user confirmed after the interaction prompt fix.
- [x] M17-03 — Author and export settings defaults. | Actual: pass | Evidence: user confirmed.

Approval (2026-12-01): "i approve the stage 17, make git checkpoint"

## Stage 18 — V2 demo and Windows release verification

See the [Stage 18 manual guide](docs/stages/18-manual.md). User-reported pass for the Stage 18 demo and release candidate.

- [x] M18-01 — Complete both demo routes. | Actual: pass | Evidence: user reported all Stage 18 manual tests passed.
- [x] M18-02 — Verify upgrade and reuse. | Actual: pass | Evidence: user reported all Stage 18 manual tests passed.
- [x] M18-03 — Inspect the release candidate. | Actual: pass | Evidence: user reported all Stage 18 manual tests passed.

Approval (2026-12-02): "everything works fine, they passed, also i approve the stage."

Publisher sign-off (2026-12-02): "I prashik , sign off the demo game for current stage." The Stage 18 manual export is `build/stage18-manual-f0399077-fbbe-4144-a423-1abb3743cf45/exports/The Last Room V2`; its `sbom.json` SHA-256 is `7f67c57dcf6dc9ff71c8498e58599eef5987c6832d68f0d7f9361352e90d0d90`. This records the candidate found in the user's Stage 18 trial; no other payload inherits this sign-off.

## Stage 19 — Authored opening and main menu

See the [Stage 19 manual guide](docs/stages/19-manual.md).

- [x] M19-01 — Authored opening and main menu. | Actual: pass | Evidence: user confirmed Stage 19 and Project Catalog passed.

Approval (2026-12-01): "the stage 19 is approved, make git commit"

## Stage 20 — Responsive layouts and reusable widgets

See the [Stage 20 manual guide](docs/stages/20-manual.md).

- [x] M20-01 — Responsive layouts and reusable widgets. | Actual: pass | Evidence: user confirmed all checks passed.

Approval (2026-12-01): "all test are passed, stage is approved, make git checkpoint"

## Stage 21 — Authored settings, pause, loading and saves

See the [Stage 21 manual guide](docs/stages/21-manual.md).

- [x] M21-01 — Authored settings, pause, loading and saves. | Actual: pass | Evidence: user confirmed.

Approval (2026-12-01): "marked the test as passed, and current stage approved, make git checkpoint."

## Stage 22 — Authored HUD and story screens

See the [Stage 22 manual guide](docs/stages/22-manual.md).

- [x] M22-01 — Authored HUD and story screens. | Actual: pass | Evidence: user confirmed.

Approval (2026-12-02): "The test is passed, and stage is also approved. Make a git checkpoint."

## Stage 23 — Python UI SDK and project-owned gameplay

See the [Stage 23 manual guide](docs/stages/23-manual.md).

- [x] M23-01 — Python UI SDK and project-owned gameplay. | Actual: pass | Evidence: user confirmed.

Approval (2026-12-02): "Test passed, and the sage is approved, head to next stage, and implement it"

## Stage 24 — Game UI migration and export parity

See the [Stage 24 manual guide](docs/stages/24-manual.md).

- [x] M24-01 — Game UI migration and export parity. | Actual: pass | Evidence: user confirmed.

Approval (2026-12-02): "test is passed, and the stage is approved, i checked you miss the git checkpoint after stage 23, let it be make sure now to commit for stage."
