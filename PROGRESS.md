# Codex evidence log

## LoreEngine Version 2 (2.0.0) editor package — 2026-12-02

- The user declared all v2 stages complete and requested a v2 executable, v2 on `main`, preserved v1 code, and a new `v3` branch. The v1 packaging commit was merged into the v2 line; `v1` retains that original checkpoint. The local v2 package is `build/LoreEngine-2.0.0-Windows-x64`. The versioned launcher and builder are under `release/v2-windows-x64` and `tools/build_v2_editor.py`.
- The pinned Windows x64 CPython 3.13.7 environment built the package with exit 0. The package's `payload.json` SHA-256 is `115c487ec8a4927121fa5d23faed971180fdc485dd4d851b2cb4eecf7dc5c9d7`. All 4,592 file hashes matched. Bundled imports of the editor, Panda3D and PySide6 passed. The launcher stayed running and started one bundled Python process with a `LoreEngine Editor` window on this host. No relocated editor or clean machine run was performed for this exact package.
- Reviewed the packaging follow-up under [REVIEW.md](REVIEW.md): the v1 launcher process contract is retained, version and release paths are updated, the local payload includes source and dependency notices, and the exact editor payload still needs separate redistribution review. [Manual checks](docs/stages/24-release-manual.md) remain unreported. Stage 18 publisher sign-off stays scoped to its existing game export.

## Stage 18 approval and checkpoint — 2026-12-02

The user reported M18-01 through M18-03 passed, approved Stage 18, and stated, "I prashik , sign off the demo game for current stage." The Stage 18 manual export found at `build/stage18-manual-f0399077-fbbe-4144-a423-1abb3743cf45/exports/The Last Room V2` has `sbom.json` SHA-256 `7f67c57dcf6dc9ff71c8498e58599eef5987c6832d68f0d7f9361352e90d0d90`; the sign-off is recorded against this candidate. The user requested no full regression run. The sole unresolved Stage 24 relocated-export menu check was rerun with `.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_stage24.py::test_stage24_relocated_export_runs_custom_ui_action --tb=short`; it exited 0 with **1 passed in 48.65 seconds**. Earlier full-suite failures and focused retests remain recorded below. Stage 18 is approved; no next stage was started.

## Stage 18 prefab import follow-up — 2026-12-02

The user reported WinError 5 during `tools.stage18_fixture` while `import_prefab` renamed a staged dependency directory. The import no longer renames those already unique asset directories; it records their stable directory names and retries transient Windows access/share denials when publishing the staged prefab. Existing imported project paths are unaffected. On Windows, `tests/unit/test_prefab_package.py` exited 0 with **3 passed in 1.75 seconds**. A new Stage 18 fixture command exited 0 and printed both project manifests, the package, the imported prefab ID and the reviewed script digest. The user's failed trial folder is partial; the manual guide now calls for a fresh GUID. Stage 18 manual outcomes remain open.

## Stage 18 implementation and gate audit — 2026-12-02

- The user authorized Stage 18 implementation if any remained and authorized closing it only if all its verification was already supported by later evidence. Stage 18 does contain unfinished integrated demo and exact-release work, so it was not marked passed or approved.
- Added `tools.stage18_fixture` to create an ordinary editable V2 demo with both endings, authored screens, four manual slots, chapter autosave, generated artwork, an approved music behavior, a nested model hierarchy and a reusable prefab imported into a second project. The fixture command exited 0. The focused integrated test exited 0 with **1 passed in 4.92 seconds**. It verified both graph routes, imported prefab structure and provenance, staged presentation and source bytes, native opening and single-window Dispatch transition. On this Windows host it measured **0.149 s** to opening, **1.241 s** to room and **0.449 s** for transition.
- Built a system-runtime Windows test candidate, relocated it, compared its full inventory and launched it with a restricted PATH and no Python environment variables. Focused test exited 0 with **1 passed in 42.14 seconds**. Candidate path: `build/stage18-export-a1aabf1a-1793-4eb1-83a0-49aa1c87dd09/test_stage18_relocated_candida0/relocated candidate`. Its `sbom.json` SHA-256 is `999fb029d61a1e53c95bdd69e9528ee88491ca0fe64ad66c6b583b39f5fd7763`. It contains 59 inventory entries, no unresolved native origin labels, generated-asset credits, required notices and the documented Microsoft VC x64 prerequisite. This local test does not establish clean-target compatibility or commercial clearance.
- The required full regression run initially exited 1 with **120 passed, 8 failed, 3 skipped in 320.49 seconds**. Two editor tests assumed the old Project Settings control count; an older story-process test expected debug output before the main menu. Updated those tests to match the current UI. Added a bounded retry for transient Windows access/share errors during asset import publication. The eight failed cases were rerun with native filesystem access: six passed, while a default-icon export menu key failed to enter gameplay and an asset import rename failed before the retry change. The two export cases then yielded one pass and one menu-focus failure; the latter passed in a later focused run after foregrounding the window.
- The final full run exited 1 with **125 passed, 3 failed, 3 skipped in 411.85 seconds**. The failures were the known clipboard assertion, Windows Recycle Bin removal and an intermittent Stage 24 exported-menu keyboard input. Clipboard and Recycle Bin passed in the permitted focused run. The Stage 24 export test had passed before this audit, but failed in the full run and later targeted retries despite a foreground wait, repeated input and pointer parking. The latter attempts showed Enter repeatedly returning to the main menu rather than starting the room. The diagnostic input changes were reverted; the gate remains unresolved. Skips were Windows junction creation, sandboxed loopback and opt-in live Ollama. No broad test rerun is planned until this specific gate is addressed.
- Reviewed the Stage 18 diff under REVIEW.md for approved script execution, prefab dependencies and rights, menu focus, native asset cleanup, Windows rename retries, save compatibility, candidate inventory, notices and prerequisites. No new dependency. The exact candidate has no publisher sign-off, offline clean-target evidence or user manual results. [Stage 18 manual guide](docs/stages/18-manual.md)

## Stage 24 approval and combined checkpoint — 2026-12-02

The user confirmed M24-01 passed, approved Stage 24, and requested a Git checkpoint, pointing out that Stage 23 had no checkpoint. Both approved stages are included in one combined checkpoint. Existing focused automated evidence applies; tests were not rerun after approval. Stage 18 remains deferred at the user's earlier request.

## Stage 24 manual handoff — 2026-12-02

- Added **Create Missing Editable Screens** to migrate legacy presentation screens on demand, preserving authored layouts, copy and artwork. Added an editable Note screen and note copy; the native story window displays it in place of the fixed note panel when authored. Updated the file map with actual test names and Stage 24 ownership.
- Focused Windows migration check exited 0 with **1 passed in 3.55 seconds** after the final validation assertions. It covered opt-in layouts, old save and preference survival, missing font and unreachable menu rejection, staged font/image provenance and the native Note overlay. The first focused attempt failed because the test wrote a generated PNG using an unsupported path type; corrected the fixture and passed.
- Focused preview and relocated export check exited 0 with **1 passed in 39.43 seconds** after the Note change. It exercised the approved Script Screen action in preview, froze and relocated the named Windows EXE, checked the exact staged presentation and approved source digest in the inventory, then invoked the action in the EXE via native keyboard input. An earlier export run also passed in 46.38 seconds. The fixture commands were verified.
- Reviewed the Stage 24 diff under REVIEW.md for migration compatibility, route reachability, resource paths, script digest approval, save and preference persistence, native teardown, packaging and dependency changes. No new dependency. Manual visual comparison, physical mouse interaction and user-specific save upgrade remain unverified. Stage 18 release sign-off remains deferred. [Stage 24 manual guide](docs/stages/24-manual.md)

## Stage 23 approval and Stage 24 start — 2026-12-02

The user confirmed M23-01 passed, approved Stage 23, and authorized Stage 24 implementation. Stage 23 approval is recorded without a Git checkpoint because no commit was requested. Stage 24 is active.

## Stage 23 manual handoff — 2026-12-02

- Added the public script UI API, authored Script Screen, custom UI button callbacks, saveable project scalar state, and project-owned world labels. Added editable walk speed, interaction range and legacy world sign setting. The old room's IDs and built-in interactions remain a compatibility adapter; the second project uses a reviewed script for its distinct door interaction. Added the concise [file map](docs/FILE_MAP.md) while tracing these paths.
- Focused Windows command: `.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp $check tests/integration/test_stage23.py tests/integration/test_stage22.py`, with a fresh `$check` under `build`. Exit 0, **2 passed in 3.88 seconds**. After tightening numeric settings validation, reran only `test_stage23.py`: exit 0, **1 passed in 2.19 seconds**. The new test covers editor persistence, rejection of unapproved source, native UI action, saved state, legacy state compatibility, project tuning, and world label cleanup. The fixture creation command exited 0. Earlier focused attempts exposed a test path type error and then passed after correction.
- Reviewed the actual diff under REVIEW.md: script callbacks retain the approval digest gate and existing exception isolation; UI actions and labels are released with the session; saved custom state is bounded and optional for old saves; no new dependency was added. Visual placement, mouse interaction, reopening the project after a real Quick Save and exported gameplay remain unverified. [Stage 23 manual guide](docs/stages/23-manual.md)

## Stage 23 plan and file map — 2026-12-02

The user authorized Stage 23 and asked for a concise file map to reduce repeated repository searches. Added [the file map](docs/FILE_MAP.md) while tracing the SDK, script approval, gameplay, presentation, narrative saves and loading paths. Recorded the implementation plan and draft manual checks. Stage 23 implementation and testing remain in progress; no manual outcome or approval has changed.

## Stage 22 approval — 2026-12-02

The user confirmed M22-01 passed, approved Stage 22, and authorized the Git checkpoint. The existing focused automated evidence applies. Stage 23 remains pending.

## Stage 22 manual handoff — 2026-12-02

- Added optional authored HUD, Choice and Ending layouts to the existing versioned presentation document and editor. Live read-only channels expose objective, chapter, subtitle, inventory, interaction prompt and controls, notices, conditional choices and ending copy. Authors may remove individual elements, including the crosshair. Arrow/Enter and number keys select choices.
- Focused Windows check: `.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp $check tests/integration/test_stage22.py`, with `$check` a fresh directory under `build`. Final exit 0, **1 passed in 2.14 seconds**. It covered editor creation, persistence, invalid channel rejection, native objective binding, removed crosshair, conditional choice rows, keyboard selection and ending text. Initial collection failed because the new test imported `RoomSession` from the wrong module; corrected before the passing runs.
- Reviewed the stage diff under REVIEW.md for fallback compatibility, layout validation, native node cleanup, input routing, resize behavior, assets, packaging and dependencies. No new dependencies. Physical appearance, pointer interaction and exported gameplay remain unverified and are included in the manual guide. Stage 23 is pending. [Stage 22 manual guide](docs/stages/22-manual.md)

## Stage 21 approval — 2026-12-01

The user passed M21-01, approved Stage 21, and authorized the checkpoint. The checkpoint uses the existing automated evidence. Stage 22 remains pending at the user's request.

## Stage 21 manual handoff — 2026-12-01

- Added editable templates for Settings, display confirmation, Pause, Loading, Loading Error, Save, Load, Overwrite, About, Credits, Licenses, and Notice Error. Bound sliders, input controls, display confirmation, live progress, and action lists to the existing runtime services. Authors can set numbered slot count and labels. Populated older numbered saves remain loadable.
- On Windows x64, `tests/integration/test_stage21.py` exited 0 with **2 passed in 8.40 seconds**. The editor check created and staged the authored layouts and rejected a confirmation screen missing Revert. The native check verified live and persisted volume, resolution selection, display rollback, authored loading, named save and overwrite cancellation, older slot visibility, and recovery after replacing the missing Dispatch model.
- Verified the scratch fixture command. Reviewed route validation, input timing, display rollback, save compatibility, and export staging. No new dependencies. The full frozen export and manual appearance remain outside the focused run. [Stage 21 manual guide](docs/stages/21-manual.md)

## Stage 20 approval — 2026-12-01

The user confirmed all Stage 20 manual checks passed and authorized the checkpoint. Used the existing automated evidence.

## Stage 20 manual handoff — 2026-12-01

- Implemented responsive anchors, nested containers, padding, per-screen appearance styles, ordered fallback fonts, image widgets, and aspect presets. Added native sliders, dropdowns, toggles, key capture, progress bars, and scrollable text and lists. Widget channels currently use screen-local values. Stage 21 binds live settings and save data.
- `tests/integration/test_stage20.py` exited 0 on Windows with **2 passed in 3.81 seconds**. The editor check covered nested geometry, a shared style, aspect previews, round-trip persistence, and invalid parent rejection. The native check used a real font, exercised controls and scroll clipping paths, and checked retained values, focus, and scroll position after resize. Earlier focused attempts exposed precision drift and incorrect Panda3D glyph lookup, which were corrected. Verified the fixture command separately.
- Reviewed Stage 20 layout compatibility, invalid references, input focus, asset validation and native cleanup. No new dependencies. Physical mouse interaction, visual layout, and fallback selection on project fonts remain in the [manual guide](docs/stages/20-manual.md).

## Stage 19 approval — 2026-12-01

The user confirmed the Stage 19 manual check and the Project Catalog follow-up, approved Stage 19, and authorized the Git checkpoint. The checkpoint uses the existing automated evidence.

## Stage 19 Project Catalog follow-up — 2026-12-01

Added **Project → Project Catalog…** to open registered projects by name. The catalog marks missing folders and offers catalog-only removal to free a name, plus a confirmed move of the project folder to the Windows Recycle Bin. The active project is protected. Stage 19's guide now uses the uniquely named scratch fixture.

On Windows, `tests/integration/test_project_catalog.py` passed in 3.27 seconds, exit 0. It opened a registered project from the dialog, removed a catalog entry without touching its files, reused the name, and recycled a generated project. The initial sandboxed run could not access the Recycle Bin. The approved native retest succeeded. Stage 19 remains awaiting the user's manual acceptance.

## Stage 19 manual handoff — 2026-12-01

- Documented Stages 19–24 for editable opening and main menu, responsive widgets, settings and game-flow screens, HUD and story screens, Python UI and gameplay, and migration and export parity. Stage 18 remains deferred.
- Added editable opening and main menu templates in Game Presentation, with draggable labels and buttons, per-widget geometry and text styling, per-screen fonts, colors, action assignment, and keyboard order. Existing presentation data supplies opening and menu copy and artwork. Play Story and the export share the native renderer.
- Ran `tests/integration/test_stage19.py` on Windows x64. The editor canvas check passed. The relocated export check initially failed because Panda3D rejected the differently cased Windows font path. After canonicalizing the path, reran that specific check. Exit 0, **1 passed in 71.94 seconds**. Verified an imported font in the payload inventory and used native keyboard input to continue through the authored opening, choose the reordered New Game action, enter Maintenance in the same window, and quit.
- Verified the scratch fixture command and reviewed compatibility, widget validation, keyboard reachability, asset provenance, and export. No new dependencies. The Qt canvas is a placement preview. The final appearance and mouse interaction are covered by [M19-01](docs/stages/19-manual.md).

## Stage 17 approval and Stage 18 deferral — 2026-12-01

The user confirmed all Stage 17 manual checks including the interaction prompt fix and authorized the checkpoint. The checkpoint uses the existing automated evidence. Stage 18 is deferred at user request. Its plan covers demo integration, compatibility and performance checks, and Windows release verification. Release verification remains pending.

## Stage 17 interaction prompt follow-up — 2026-12-01

The user reported that the new interaction binding worked but the HUD still showed E. The context prompt and controls help now use the active bindings, with names for mouse buttons. The focused native test `tests/integration/test_stage17.py::test_stage17_native_display_and_live_controls` exited 0 with **1 passed in 3.01 seconds**. It verified that the brass key prompt shows R after remapping and that only R picks up the key.

## Stage 17 manual handoff — 2026-12-01

- Implemented the native Settings screen, per-player preferences, capped fullscreen selection and timed rollback, live gains and control remapping, editor defaults, and an authored Settings title and text.
- On Windows 11 x64 build 26300, `.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp $check tests/integration/test_stage17.py` exited 0 with **3 passed in 6.39 seconds**. The three checks covered native fullscreen and windowed mode rollback, live audio and controls, preference persistence and conflicts, and authoring data carried into the staged export. The frozen EXE and alternate display drivers remain part of manual acceptance.
- Reviewed the Stage 17 diff, including the display fallback, data separation, menu keyboard access and dependency footprint. No new dependencies. [Stage 17 manual guide](docs/stages/17-manual.md)

## Stage 16 approval — 2026-12-01

The user confirmed M16-01 through M16-03 passed, approved Stage 16 and authorized the Git checkpoint. Used the recorded Stage 16 automated evidence.


## Stage 16 manual handoff — 2026-12-01

- **A16-01:** Saved an authored opening, menu, loading screen, local notice and autosave setting through the Qt editor. Reopened the project and confirmed the saved values and default behavior for a project without presentation data. A missing local notice was diagnosed in the editor, and missing artwork was diagnosed in preview preparation and export preflight.
- **A16-02:** Exercised the opening, native menus, loading artwork, pause, resume and teardown. Verified numbered slot writes and overwrite cancellation, preservation of a previous save after a failed JSON write, corruption and incompatibility isolation, F5/F8/F9 state restoration, autosave policies, and retry after restoring a missing Dispatch asset. The native window handle stayed the same.
- **A16-03:** Built and relocated a Project Story Windows EXE. Verified the staged artwork, provenance and local and engine notices. With a system-only PATH and no Python environment variables, used native keyboard messages to continue through the opening and main menu, enter Maintenance and quit from Pause with exit code 0.
- Focused command: `.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp $check tests/integration/test_stage16.py tests/integration/test_export.py::test_stage16_relocated_story_export_presentation_and_menu`, with `$check` set to a fresh directory under `build`. Windows 11 x64 build 26300, CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16. Exit 0, **3 passed in 74.33 seconds**. Verified the fixture generator separately with the setup command in the manual guide.
- Reviewed the active diff for save compatibility, scene and native UI teardown, trusted script approvals, asset paths and export contents. The stage adds no dependencies and preserves quick saves and chapter checkpoints at their existing paths. The user's manual checks cover physical navigation, visual appearance, audible pause and Windows file associations. Prior stage gates are outside the focused run. [Stage 16 manual guide](docs/stages/16-manual.md)

## Stage 16 plan — 2026-12-01

Recorded Stage 15 checkpoint `8919df6` and completed the Stage 16 plan. It covers the single-window menu lifecycle, authored presentation and shipped notices, three manual save slots, an autosave slot, legacy saves, and failure recovery. The draft guide describes the planned fixture, controls and Windows checks. Stage 16 implementation is pending. [Implementation plan](docs/stages/16.md) · [Draft manual guide](docs/stages/16-manual.md)

## Stage 15 approval — 2026-12-01

The user confirmed M15-02 and M15-03 passed after the save and export follow-ups. With the prior M15-01 pass, all three manual checks are accepted. The user explicitly approved Stage 15 and authorized the Git checkpoint titled “Complete Stage 15 authored scenes and single-window loading.” [Manual acceptance](MANUAL_TESTS.md#stage-15--authored-scenes-and-single-window-loading)

The required Stage 15 automated checks and review are complete. The latest native full run retained the Stage 14 baseline clipboard failure. The isolated clipboard test passed with Qt's offscreen backend, as recorded below. Stage 16 is next for planning.

## Stage 15 export publication follow-up — 2026-12-01

The user reported Windows error 5 at M15-02 step 4. The freezer log showed that Panda3D reached the end of the build and the console identified the final directory rename as the failing operation. Holding a file open inside a test payload reproduced the same Windows error on rename.

The exporter now retries Windows access, sharing and lock errors during final publication, with up to 6.85 seconds of total backoff. The same completed payload and inventory are used for every attempt. The named output appears with the atomic rename, and a destination that appears during retry is preserved. Each failed attempt is recorded in the build log. The editor runs the build and retry in its export child process. [Manual guide](docs/stages/15-manual.md#m15-02--load-and-transition-in-one-window)

On Windows 11 x64, `.\.venv\Scripts\python.exe -m pytest -q tests/unit/test_exporter.py --tb=short` exited 0 with **8 passed** in 5.78 seconds. The new cases held a real Windows file handle and exercised lock release, a persistent lock and a destination created during retry. The Windows CLI export of the user's `authoring` fixture exited 0 using `--startup story --output-parent` and a fresh `exports-retest-25d4af41` destination parent. All 67 payload records matched the generated inventory, the Dispatch desk retained its authored X position of `1.6`, and temporary build cleanup completed.

The resulting `The Last Room 02eff4.exe` opened Maintenance in its native window under a restricted PATH with no Python environment variables and closed with exit code 0. The full regression command `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 1 with **120 passed, 1 failed and 3 skipped** in 215.52 seconds. Both relocated Windows builds passed. The only failure was the Copy Audio ID clipboard assertion previously reproduced on the Stage 14 checkpoint. Its offscreen rerun exited 0 with **1 passed** in 4.19 seconds. Compilation and `git diff --check` passed.

Reviewed publication order, Windows error handling, concurrent destinations, cleanup and inventory integrity under [REVIEW.md](REVIEW.md). M15-02 awaits manual retest from the editor.

## Stage 15 manual save follow-up — 2026-12-01

The user passed M15-01. At M15-02 step 3, F8 loaded the Dispatch checkpoint and F9 showed a missing-file message. The scratch project contained `checkpoint.json` and the manual save slot was empty. The gameplay regression now sends the F5 event through the game input binding.

F9 now explains when its save slot is empty. Write and read failures use short HUD messages and log the underlying diagnostics. The existing Pause screen offers **S Save story**, and the guide asks the tester to wait for **Story saved** before leaving Maintenance. [Manual guide](docs/stages/15-manual.md#m15-02--load-and-transition-in-one-window)

On Windows 11 x64, `.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_gameplay.py -k authored_transition --tb=short` exited 0 with **2 passed** in 26.52 seconds. The tests exercised the empty-slot message, F5 and Pause save input, and restoration of the saved Maintenance pose and key through F9. They also checked the separate F8 checkpoint and native window identity.

The full Windows run `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 1 with **117 passed, 1 failed and 3 skipped** in 257.58 seconds. Both relocated EXEs passed native F5, F8 and F9 in the same window. The single failure was the Stage 14 Copy Audio ID assertion in `test_music_import_reviewed_play_and_stop`, where Qt's Windows clipboard returned an empty string. The isolated test reproduced the same assertion on this tree and in a scratch copy of the Stage 14 checkpoint `dfff125`. The isolated test exited 0 with **1 passed** in 5.45 seconds using `QT_QPA_PLATFORM=offscreen`.

Reviewed the save and load input paths, HUD messages, logger diagnostics and packaged behavior under [REVIEW.md](REVIEW.md). M15-02 awaits manual retest.

## Stage 15 manual handoff — 2026-12-01

The user authorized Stage 15 and requested a separate Stage 14 Git checkpoint after planning. Implemented authored scene assets, startup and chapter scene controls, and a shared loading path for editor preview and standalone. [Stage plan](docs/stages/15.md) · [Architecture decisions](docs/architecture/DECISIONS.md)

### A15-01 — Edit both demo rooms

The editor test switched scenes through the Project menu, edited the Dispatch desk, saved and recovered the secondary scene, changed the chapter destination, selected startup, and reopened the project at the saved startup scene. The legacy demo migration retained the project ID and story revision, then saved Dispatch in the scene catalog.

### A15-02 — Load and transition in one window

The native gameplay tests collected the physical key, used the door, and reached both endings. They checked the native window handle through Dispatch and F9/F8 slot loads, rendered the authored Dispatch model, and verified the checkpoint spawn and carried inventory. Relocated standalone EXEs in windowed and borderless fullscreen modes loaded the authored Dispatch chapter through F8 and kept their original Windows handles.

### A15-03 — Handle transition failure

The editor showed the missing chapter scene and disabled Play Story. The exporter CLI rejected the fixture with exit code 1, named the missing destination and produced zero export files. The native gameplay tests temporarily moved the real Dispatch model, resized the same window on the error screen, and restored the model and retried. Dispatch loaded and recorded the checkpoint after activation. The error state had released the outgoing scene nodes, audio voices and Bullet bodies, character and trigger.

### Regression and review

On Windows 11 x64 build 26300 with CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **118 passed and 3 skipped** in 228.91 seconds. The skips cover sandbox directory-link creation, sandbox loopback and opt-in Ollama. The fixture generator, compilation, `pip check` and `git diff --check` passed.

Reviewed manifest and save compatibility, native teardown, scene-specific script approvals, dependency inventory and packaging under [REVIEW.md](REVIEW.md). Final review removed empty script sessions and dropped the outgoing project snapshot during loading. Native instantiation is batched, with a single importer call able to exceed the frame budget. [Manual guide](docs/stages/15-manual.md)

After those review changes, `.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_gameplay.py tests/integration/test_stage08.py tests/integration/test_export.py tests/integration/test_runtime.py --tb=short` exited 0 with **28 passed** in 151.10 seconds. Stage 15 awaits M15-01 through M15-03 and explicit approval.

## Stage 14 Git checkpoint — 2026-12-01

Created the user-authorized checkpoint `dfff125` on `codex/v2`, titled “Complete Stage 14 project settings and music authoring.” It includes the Stage 17 display-plan clarification attached to the Stage 14 approval. Stage 15 planning and implementation are separate from the checkpoint.

## Stage 14 approval — 2026-12-01

The user confirmed all three Stage 14 manual checks passed and approved the stage conditional on later-stage coverage of adaptive fullscreen startup and player resolution controls. Stage 17 already planned fullscreen by default, hardware-supported resolutions, player display mode changes, remembered preferences and timed rollback. Its plan and manual guide now explicitly specify the project's maximum resolution and checks on different displays. Stage 14 is approved. Stage 15 remains pending. [Stage 17 plan](docs/stages/17.md)

## Stage 14 pause and project settings retest — 2026-12-01

- The user passed M14-01. For M14-02 they confirmed Stop silenced music and the other steps worked, and reported that Pause froze only the scene. Editor Pause and Resume now stop and restart the active native voices while preserving playback position. The regression confirmed both the native sample cursor and the simulation tick count stayed fixed during Pause and advanced on Resume.
- Moved project naming into Project Settings and opened the same form during New Project. The first manifest saves initial settings. Renaming uses the existing project catalog and keeps its immediate persistence. The editor regression exercised duplicate-name rejection, initial persistence and rename through the dialog.
- On Windows 11 x64, the focused run `.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_editor.py -k 'settings or music_import' --tb=short` exited 0 with 3 passed. The full suite `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **114 passed and 3 skipped** in 141.51 seconds. The existing skips cover sandbox directory links, sandbox loopback and opt-in Ollama. Compilation and `git diff --check` passed. Reviewed native cursor handling, teardown, catalog validation and first-save persistence. M14-02 retest and M14-03 acceptance are pending. [Manual guide](docs/stages/14-manual.md)

## Stage 14 manual handoff — 2026-12-01

Authorized after Stage 13 approval. Implemented validated release metadata, per-project startup display defaults and WAV music authoring with reviewed SDK playback in editor Play and standalone. [Stage plan](docs/stages/14.md) · [Architecture decisions](docs/architecture/DECISIONS.md)

### A14-01 — Project settings persistence

The regression suite exercised Project Settings validation, per-project values, legacy defaults, autosave recovery, scene-only saves against newer metadata, and saved settings staged into a relocated Windows export. Windows returned an error for the initial exclusive fullscreen probe at 1920 × 1080. The implementation uses borderless fullscreen at the desktop resolution. The final native export tests passed at the saved windowed 960 × 640 size and in fullscreen without a title bar at the current desktop size.

### A14-02 — Music import and reviewed playback

The editor test exercised WAV import, truncation rejection and cleanup, audition, clipboard UUID, approved Play, timed stop, restart and runtime teardown. Relocated EXEs ran approved playback, gain and stop calls with a restricted PATH and no Python environment variables. A native XAudio2 probe confirmed both voices advanced samples and exposed the requested master, music and effects gains. The pinned-wheel inventory recheck ran `.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_export.py -k default-icon --tb=short --basetemp <scratch>` and exited 0 with 1 passed in 37.90 seconds. The resulting SBOM recorded XAudio2 as a Windows system component and identified bundled libffi from the pinned wheel. The packaged CPython notice included the libffi terms.

### Regression and review

On Windows 11 x64 build 26300 with CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **113 passed and 3 skipped** in 132.58 seconds. The skips were sandbox directory-link creation, sandbox loopback and opt-in live Ollama. Compilation, `pip check`, the fixture generation command and `git diff --check` passed.

Reviewed compatibility, project paths and save order, WAV validation and worker publication, trusted script entry points, native buffer lifetime and teardown, and packaged notices under [REVIEW.md](REVIEW.md). Buffered playback has a 64 MiB PCM limit per track. No unresolved critical implementation blocker remains. Audible verification and manual approval remain pending. [Manual guide](docs/stages/14-manual.md)

## Stage 13 approval — 2026-11-30

- The user confirmed that the unified picker imported the GLB fixture, passed M13-03, approved Stage 13 and authorized its Git commit. All three manual checks passed. Review is complete and the final full automated run passed 110 tests with three recorded skips.
- The authorized checkpoint is titled "Complete Stage 13 nested hierarchy and reusable prefab packages". Stage 14 remains pending at the user's direction.

## Stage 13 import picker retest — 2026-11-30

- The user passed M13-01 and M13-02 and reported that M13-03's package picker hid the loose GLB fixture. The other M13-03 steps worked. The screenshot showed the package-only file filter.
- Combined the two import entry points into **Assets → Import…**. The default filter includes loose assets and the package manifest. The chosen file is routed to the existing asset or package importer. Updated the [M13-03 guide](docs/stages/13-manual.md#m13-03--transfer-between-projects).
- Reviewed the UI routing and existing validation under [REVIEW.md](REVIEW.md). The focused run exited 0 with **4 passed**, including a real GLB and prefab package import through the same editor action with test-controlled file selections. The Windows full run `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **110 passed and 3 skipped** in 210.70 seconds. Compilation and `git diff --check` passed. The native picker retest and stage approval remain pending.

## Stage 13 manual handoff — 2026-11-30

- The user authorized Stage 13 after the approved Stage 12 checkpoint `9a46441`. Implemented nested group authoring, drag reparenting with native world-pose preservation and undo/redo, reusable prefab packages, and editor provenance controls. [Stage scope](docs/stages/13.md) · [Architecture decisions](docs/architecture/DECISIONS.md)
- On Windows x64 with CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **110 passed and 3 skipped** in 257.02 seconds. The suite exercised the editor hierarchy drop handler and isolated Bullet Play, repeated prefab placement, asynchronous package transfer with a rendered model and material, glTF buffers, dependency ID remapping, script source review boundaries, and invalid package rejection. The permitted junction and local loopback rerun exited 0 with **2 passed**. Opt-in live Ollama stayed skipped.
- An early test exposed a Panda3D filename issue on long Windows texture paths. Texture validation now reads bytes through the native decoder, and runtime material loading uses that path for long Windows filenames. An early regression run timed out waiting for a worker while the test repeatedly called Qt's wait helper. The final test waits on the actual completion signal.
- Reviewed normal entry points, legacy manifests, checksums and portable paths, partial import cleanup, provenance, and script approval under [REVIEW.md](REVIEW.md). Verified the manual fixture commands, Python compilation and `git diff --check`. No dependencies were added. Physical dragging, Explorer package handling and approval remain at the [Stage 13 manual gate](docs/stages/13-manual.md).

## Stage 12 approval — 2026-11-30

- The user passed M12-04, approved Stage 12 and authorized the Git commit. All four manual checks passed. The final automated run passed 105 tests with three recorded skips. Review is complete and there are no open stage blockers.
- The authorized checkpoint is titled “Complete Stage 12 project naming and Windows exports.”

## Stage 12 optional game icon handoff — 2026-11-30

- The user confirmed M12-01 through M12-03 passed and requested a per-export Windows EXE icon before approving Stage 12. Added a PNG picker and embedded the selected image through the existing Panda3D freezer. An empty field keeps the default application icon behavior. [M12-04](docs/stages/12-manual.md#m12-04--custom-and-default-exe-icons)
- Verified the manual PNG fixture command and ran the exporter tests on Windows x64. The focused run exited 0 with **9 passed** in 120.96 seconds. Windows extracted an icon from the custom EXE, and both custom and default builds launched after relocation. Invalid input checks and the export dialog regression passed.
- On CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **105 passed and 3 skipped** in 148.74 seconds. The skips were the existing sandbox junction and loopback cases and opt-in live Ollama. Reviewed the chooser, bounded validation, build resources, fallback, and SBOM behavior under REVIEW.md. No dependencies changed. M12-04 manual acceptance and Stage 12 approval are pending.

## Stage 12 export dialog retest — 2026-11-30

- The user passed M12-01 and M12-02 and reported that M12-03 failed before the dialog opened. PySide6 raised a `TypeError` because the game-name preview passed two strings to `QFormLayout.addRow`. The neighboring framebuffer warning appeared in the editor logs during successful automated runs as well.
- Changed the preview to a `QLabel`. Added a regression that triggers the real Export Standalone action, observes the modal dialog and checks its resolution fields, destination and game-name preview. Reviewed the focused diff and verified the regression directly.
- On the same Windows environment, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **103 passed and 3 skipped** in 154.21 seconds, including the real Windows export and relocated launch. The three skips are the existing sandbox junction and loopback cases and the opt-in live Ollama check. Manual M12-03 retest and stage approval remain pending.

## Stage 12 manual handoff — 2026-11-30

- Implemented project naming, rename, title-bar display, a persistent local catalog, v1 manifest migration and named Windows outputs. Recorded the project identity, recovery and packaging decisions in [DECISIONS.md](docs/architecture/DECISIONS.md).
- On Windows x64 with CPython 3.13.7, PySide6 6.8.3 and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short` exited 0 with **102 passed and 3 skipped** in 109.52 seconds. The native export test built the system-runtime profile, checked the folder and executable name, rejected an output collision, verified SBOM provenance, and launched the relocated `Café Atrium.exe` from an unrelated working directory with a restricted PATH. It verified the exact native title and clean exit. A preceding focused run verified the stock profile as well.
- The separate, permitted junction and local loopback rerun exited 0 with **2 passed**. The opt-in live Ollama case remains skipped. The final focused project editor, project storage and exporter unit run exited 0 with **19 passed**, including duplicate-name and duplicate-identity checks on open.
- Verified the [Stage 12 guide](docs/stages/12-manual.md) fixture generation and v1 manifest conversion on Windows. Reviewed catalog scope and locking, malformed names, metadata-only rename, recovery, exporter collision handling, runtime-only payload and native provenance under [REVIEW.md](REVIEW.md). No new dependencies were added. `git diff --check` and Python compilation passed. Manual acceptance and approval are pending.

## Stage 12 kickoff — 2026-11-30

- The user approved the v2 plan and explicitly authorized Stage 12. Scope and planned checks are recorded in the [stage plan](docs/stages/12.md) and [manual guide](docs/stages/12-manual.md).

## Version 2 planning — 2026-11-30

- Saved Stages 12–18 with request coverage, implementation scope, regression targets and draft manual guides. [Roadmap](ROADMAP.md)
- Stage 11 is approved at `6a64d98`. Stage 12 is awaiting authorization to start. All v2 feature stages are pending.
- The plans scope project-name uniqueness to the local editor catalog and keep source folders stable on rename. Scene loading and one-window transitions precede the menu and player settings, which depend on that lifecycle. The audio backend and display mode changes require live Windows verification in their respective stages.

## Stage 11 closure — 2026-11-30

- The user accepted the revised dark palette with "With this you can close the stage 11," and explicitly authorized the Stage 11 checkpoint on `codex/v2`. The four original manual checks and the palette follow-up are recorded in [MANUAL_TESTS.md](MANUAL_TESTS.md).

## Stage 11 dark palette revision — 2026-11-30

- The user reported M11-01 through M11-04 passed and requested a black and gray dark theme with less mint. Revised the editor surfaces, controls, viewport surround, and selection colors. Retained mint for the original mark and links.
- Reviewed the palette change under [REVIEW.md](REVIEW.md). Captured the running editor with the hierarchy selection and an active menu item and verified that both highlights render in gray. The change is limited to editor presentation and has no project-format or dependency changes.
- On Windows with the existing Python 3.13.7 environment, `.\.venv\Scripts\python.exe -m pytest -q -rs` exited 0 with **91 passed and 3 skipped** in 89.03 seconds. Junction and loopback tests passed on a permitted rerun (exit 0, **2 passed** in 1.23 seconds). The opt-in live Ollama test remains skipped with `LOREENGINE_TEST_OLLAMA` unset.
- Awaiting the user's visual confirmation of the revised dark palette. [M11-05](docs/stages/11-manual.md#m11-05--revised-dark-palette)

## Stage 11 manual handoff — 2026-11-30

- Created local `codex/v2` from the approved v1 checkpoint `dee5b03`. Local `main` and `origin/main` still point to that checkpoint. The v2 development version is `2.0.0-dev`.
- Implemented LoreEngine dark and light palettes, symbolic editor toolbar actions, a shared editor and Explorer mark, persistent theme and typography settings, and About and Licenses dialogs. The Explorer launcher is a Windows shortcut for the source checkout. The licensing viewer shows the available repository documents and bundled licenses.
- On Windows with Python 3.13.7, PySide6 Essentials 6.8.3, and Panda3D 1.10.16, `.\.venv\Scripts\python.exe -m pytest -q -rs` exited 0 with **91 passed and 3 skipped** in 109.60 seconds. A rerun of `tests/unit/test_asset_paths.py::test_directory_link_cannot_escape_project` and `tests/unit/test_assistant.py::test_ollama_protocol_against_simulated_http_server` with junction and loopback access exited 0 with **2 passed**. The opt-in live Ollama test remains skipped with `LOREENGINE_TEST_OLLAMA` unset.
- Confirmed the generated shortcut points to the editor entry point and matching ICO, launched the shortcut and observed a LoreEngine Editor window, and inspected editor captures in both themes. Reviewed the stage diff under [REVIEW.md](REVIEW.md) for action compatibility, runtime and project boundaries, license scope, and source-launch behavior. Interactive Explorer rendering and PDF hand-off remain in the [manual gate](docs/stages/11-manual.md).

## LoreEngine Version 1 (1.0.0) — baseline complete

- The user explicitly approved Stage 10 after all six manual tests passed and the automated skips were reviewed. All eleven original stages, 00 through 10, are approved.
- The Version 1 checkpoint closes the original development and demo milestone. Future Version 2 features are open for separate planning. Stage 09's publisher approval remains scoped to the exact export identified in its release evidence.

## Stage 10 manual results and skipped-test follow-up

- The user explicitly passed M10-01 through M10-06. Stage approval is still pending.
- Reran `test_directory_link_cannot_escape_project` and `test_ollama_protocol_against_simulated_http_server` with junction and loopback access. Both passed in 1.91 s. The ordinary sandbox had skipped those operations. The opt-in live Ollama pytest case was skipped because `LOREENGINE_TEST_OLLAMA` was unset. It passed separately in Stage 07, and the user confirmed real generation and review/play in Stage 10.
- The skipped tests leave no uncovered Stage 10 acceptance blocker. Any public release uses its own exact-payload approval, independent of this manual milestone.

## Stage 10 manual handoff — 2026-11-30

- Prepared The Last Room as an ordinary editable project. The fixture reuses the established key, door, note, switch and Dispatch game flow and adds stored light and fog settings and opening text. The editor export dialog can select the existing system-runtime build profile.
- Windows regression command `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` reported 89 passed and three existing skips in 188.57 s. The suite covers runtime endings and save/load, fixture validation and restore, and the Stage 09 frozen-build smoke path. The skipped live-inference case and hardware-dependent validation remain for manual checks.
- Created and profiled `build/stage10-demo-review/project`, exported the 960 × 640 system-runtime candidate and verified its inventory. The candidate launched from a relocated folder with Python removed from PATH and no Ollama process. The native runtime started and shut down with exit 0. The 60-frame render/readback profile and inventory comparison are in the [demo release notes](docs/stages/10-release.md).
- Reviewed the candidate against the Stage 09 baseline and [REVIEW.md](REVIEW.md). The executable and project files changed. The Stage 09 approval has its original exact-payload scope. Stage 10 manual checks are pending and any future distribution uses the inventory of the build being distributed.

## Stage 10 kickoff — 2026-11-30

- Checkpointed approved Stage 09 at `d70a4ef`. Opened the [demo and release-readiness plan](docs/stages/10-plan.md) and linked the [manual guide](docs/stages/10-manual.md). The user requested that future feature work remain open for later stages.

## Stage 09 publisher approval and gate closure

- Prashik reviewed the evidence and notices, confirmed he has the rights to publish the Stage 09 game, and approved the exact final candidate as publisher. The recorded SBOM digest matched, and a fresh inventory matched all 48 listed files. Automated checks, manual acceptance and the additional clean-VM retest are complete.
- Stage 09 is approved. Stage 10 remains pending. See the [release evidence](docs/stages/09-release-evidence.md) for the candidate scope and prerequisite.

## Stage 09 system-runtime VM retest passed

- The user confirmed that the exact `build/stage09-release-evidence/final` candidate worked on their Windows VM. The additional clean-target check is passed. Publisher sign-off for the exact payload remains open.

## Stage 09 VM prerequisite retest

- The user reported that the system-runtime candidate produced a Windows loader error for `VCRUNTIME140.dll` in the VM. The prerequisite profile requires the Microsoft Visual C++ v14 x64 runtime in the guest OS. Its retest remains open. The previous bundled-runtime manual results still apply to that candidate.

## Stage 09 release evidence follow-up — 2026-11-30

- Added the Windows system-runtime export profile and verified real standalone startup and normal shutdown using Microsoft VC DLLs loaded from System32. The candidate omits the app-local copies and documents Microsoft's prerequisite. Confirmed CPython and 14 associated native files match the official Windows embeddable archive and bundled its full notice. Identified embedded Bullet 2.84 and bundled its license.
- Completed the Cg-free comparison using an official experimental wheel. The Cg-free bundle passed inventory and launched, and four of 76,800 rendered pixels differed. An intermittent OpenGL error on that wheel supports keeping the pinned stock renderer for the candidate.
- The Windows regression suite `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0, with 88 passed and three existing environment-dependent skips in 105.91 s. Reviewed the changes, prerequisites and payload scope against [REVIEW.md](REVIEW.md). The [release evidence](docs/stages/09-release-evidence.md) identifies the exact candidate and the remaining publisher and VM checks.

## Stage 09 manual approval — 2026-11-30

- The user explicitly passed M09-03 and M09-04 on a Windows VM and approved Stage 09. They reported smooth gameplay, audible audio and successful playthroughs of both endings. All four manual checks are now recorded as passed.
- The user approval and technical test results are recorded separately from the open commercial payload gate and Cg-free rendering comparison. Stage 10 is pending.

## Stage 09 audio retest passed

- The user confirmed audible interaction cues and normal operation in both the rebuilt `export-audio-retest` and a fresh `export-02`. Recorded the retest as passed. M09-03 and M09-04 remain pending.

## Stage 09 standalone audio follow-up

- The user confirmed M09-01 and M09-02 and reported silent standalone interaction cues. Checked the submitted `export.build.log` and confirmed both stock Cg DLLs in the export and SBOM. Explorer may hide the final `.log` extension.
- The original export contained three valid WAV files with zero registered cue assets. Saving the generated cue project after import fixes the staged manifest. The standalone launcher now validates the required registrations and files at startup. Rebuilt the user's fixture to `export-audio-retest` alongside the original export and verified all three files resolve from its manifest.
- Audible key, door and switch cues remain for the user's retest. M09-03 and M09-04 remain pending.
- `.venv\Scripts\python.exe -m pytest -q -rs tests/unit/test_exporter.py tests/integration/test_export.py tests/integration/test_gameplay.py` exited 0 with 17 passed in 111.93 s. The frozen-build test checked the registered WAV files and launched the rebuilt bundle.

## Stage 09 standalone exporter

- Implemented a Windows x64 test exporter in the editor and command line. The build preflights the saved project, resolution, startup mode, asset references and reviewed script hashes. A separate process freezes the runtime, stages game data and audio, writes notices and an exact file inventory, and publishes to a new folder without replacing earlier builds.
- Confirmed the stock candidate opens natively from a relocated directory with Python removed from PATH and uses the requested 960 × 640 client size. The automated smoke test includes a staged glTF model, startup logging, normal window close and a negative review-evidence check. Runtime regression tests exercise both story endings.
- The stock candidate keeps the two verified Cg DLLs and bundles their license. The native inventory records imports and matches files to wheel entries by hash. The Cg-free flag rejects the stock wheel. A Cg-free build and rendering comparison remain pending because the required Windows compiler and SDK were not found on the development host. The Microsoft runtime provenance and publisher conditions still need review. [Panda3D Windows build prerequisites](https://github.com/panda3d/panda3d#building-panda3d)
- The [manual guide](docs/stages/09-manual.md) documents the test export and the user's clean Windows VM procedure. Manual outcomes and commercial clearance are pending.
- Windows x64, CPython 3.13.7. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 87 passed and three existing environment-dependent skips in 117.89 s. Verified the real frozen build and GLB launch, editor subprocess preflight, malformed and changed input rejection, and package review matching. The separate stock-wheel command with `--cg-free` returned exit 1 and the expected diagnostic. Compile and whitespace checks passed. Reviewed against [REVIEW.md](REVIEW.md) for asset paths, exact-source approval, process lifetime, bundled dependencies, and redistribution evidence.

## Stage 09 Cg provenance follow-up

- Verified both Stage 00 NVIDIA Cg binaries against the signed official Windows installer. Reviewed the installer license and recorded the exact hashes, grant and obligations in the [Cg audit](docs/stages/09-cg-audit.md). The full commercial payload review remains pending.

## Stage 09 kickoff — 2026-11-30

- Created and verified checkpoint `4e49d11` for Stage 07 warm-up and acceptance. All stages through 08 are approved.
- Drafted the [Stage 09 plan](docs/stages/09-plan.md) and linked the [planned manual procedure](docs/stages/09-manual.md). Export implementation and acceptance testing are pending.
- Carried forward the commercial redistribution gate for the exact payload. Stage 00 found NVIDIA Cg DLLs in the stock build. Stage 09 will evaluate a Cg-free GLSL candidate, audit recursive dependencies, and require a clean Windows x64 launch.
- The user will provide and operate the clean Windows VM for M09-03 during manual acceptance.

## Stage 07 approved — 2026-11-30

- The user confirmed that M07-01 through M07-06 all passed after the Ollama warm-up update and explicitly approved Stage 07. Recorded the results in [MANUAL_TESTS.md](MANUAL_TESTS.md).
- Checked the acceptance gate against the prior Windows regression, the opt-in live Ollama result and the completed review. No Stage 07 blockers remain. The warm-up update and approval records await authorization for a Git checkpoint. Stage 09 remains pending.

## Stage 07 Ollama timeout follow-up — 2026-11-30

- The user confirmed that Ollama and the model were installed, then reported a proposal timeout in M07-01. The assistant now warms the model on a worker when the dock opens, gates proposal controls until readiness, and offers a retry on error. The dock renews a two-minute keep-alive while open and stops renewing when closed. Warm-up and generation each allow up to five minutes of response wait. See the [Stage 07 retest procedure](docs/stages/07-manual.md).
- Live runs confirmed warm-up and response delivery. The initial replies exposed double-escaped source and an unsupported import. The proposal path now normalizes a single-line double-escaped script before validation and states the import allowlist in its prompt. AST validation, the reviewed diff, and the source approval gate still apply.
- On Windows, `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` reported 82 passed and three environment-dependent skips. After tightening the final prompt, the assistant unit suite ran with `LOREENGINE_TEST_OLLAMA=1` and loopback access. All six passed in 50.95 s, including warm-up and validation of a real model proposal for the M07-01 prompt. The test inspected the proposal without executing it. Reviewed worker lifetime, retry, model residency, and source approval. User manual outcomes and Stage 07 approval remain pending.

## Stage 08 approved and checkpointed — 2026-11-29

- The user reported that all seven Stage 08 manual checks passed and explicitly approved Stage 08. Recorded M08-01 through M08-07 in [MANUAL_TESTS.md](MANUAL_TESTS.md).
- Gate rerun on Windows with `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 80 passed and three existing skips in 55.46 s. The skips cover restricted junction creation, the sandboxed loopback test, and opt-in live Ollama inference. Reviewed Stage 08 scope, acceptance evidence and outstanding limitations. No Stage 08 gate blockers remain.
- Authorized checkpoint subject is “Complete Stage 08 testing and checkpoint Stage 07 implementation.” It includes the completed Stage 07 implementation with live Ollama and manual acceptance still pending. The user reported installing Ollama and pulling the model. Stage 07 manual testing is next, with Stage 09 pending.

## Stage 08 manual handoff — 2026-11-29

- The user approved the Stage 08 implementation plan. Implemented visual links for event, timed and choice edges, runtime graph validation, dialogue and objective panels, component search, undoable atmosphere presets, measured viewport statistics, and a cinematic camera and subtitle timeline.
- Story Play starts the project's native room and streams bounded read-only debugging data. It uses the existing source approval gate and runs independently of Ollama. The sequencer previews inside the editor, saves with the graph, and plays on entry to its assigned node.
- Windows x64, CPython 3.13.7, and the pinned development environment. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 80 passed and three skipped in 48.51 s. New tests exercised graph edits, validation and save/reopen, Qt search and selection, native fog and light colors, measured rendering, timeline interpolation and cue bounds, preview restoration, native playback and room-event telemetry, and the actual Qt-to-game process stream. The three skips were the existing restricted junction and loopback checks and opt-in live Ollama inference. The first two passed separately at earlier gates.
- Generated both scratch fixtures with `.venv\Scripts\python.exe -m tools.stage08_fixture`, giving the invalid fixture the `--broken` flag. Both commands exited 0. Running the gameplay CLI on the broken graph exited 2 and identified `find_key` and `missing_node`. `pip check` exited 0 and `git diff --check` exited 0 with line-ending warnings.
- Reviewed against [REVIEW.md](REVIEW.md), including invalid drafts and Play validation, Stage 06 graph compatibility, native camera lifecycle, Qt process teardown, source authority, and dependency impact. Stage 08 adds no dependencies or distributable assets. Standalone export remains a later gate. Story changes require explicit Project Save. Scene recovery remains separate. Loading a save on a cinematic node restarts the shot.
- Stage 08 is awaiting the user's [M08-01 through M08-07 results](docs/stages/08-manual.md) and stage approval. Stage 07's live inference and acceptance remain pending.

## Stage 08 plan revision — 2026-11-29

The user requested explicit component-search and dialogue/objective editor coverage and added the cinematic sequencer to Stage 08. Revised the plan, acceptance matrix and draft manual guide. Added M08-05 through M08-07 to the manual record. Implementation remains pending.

## Stage 08 plan review and sequencing — 2026-11-29

The user authorized preparing Stage 08 ahead of Stage 07 acceptance while Ollama and its model install. Stage 08 is active for planning and does not depend on live inference. Stage 07 remains blocked on its live test and manual checks, with approval pending. Added the [Stage 08 plan](docs/stages/08-plan.md) and linked the [draft manual guide](docs/stages/08-manual.md). Implementation is pending plan review.

## Stage 07 manual handoff — 2026-11-29

- The user confirmed that gameplay tones were audible on wired headphones and speakers, with intermittent audio through their Bluetooth headphones. No game audio change was requested.
- Implemented the loopback Ollama adapter, asynchronous editor requests, bounded scene/asset/story/SDK context, structured validation, a diff approval dock, and one undoable script-and-attachment transaction. Added the scratch room fixture and first-person Play command. It uses Stage 04 source approval and starts a separate game process independent of the provider.
- Windows x64, CPython 3.13.7. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 76 passed and three skipped in 48.84 s. Context and safety checks, exact preview, cancellation, undo/redo, rollback and model-independent native door interaction were exercised. The simulated HTTP test was skipped in the network sandbox and passed separately with loopback permission in 1.49 s. The unchanged junction test passed at the previous gate. The remaining skip is real inference.
- Generated a scratch room with `.venv\Scripts\python.exe -m tools.stage07_fixture <fresh-directory>`. Launched a saved room with its approved source digest and no Ollama connection, found the Windows game window, and closed it with exit 0. The known cursor-confinement warning appeared.
- Checked the official Ollama 0.40.19 package using winget. The package-manager transfer remained at zero bytes. A verified-source direct download was projected to take over an hour at the observed throughput. Stopped the two test transfers before installation. Real inference remains unverified. The [manual guide](docs/stages/07-manual.md) includes the official setup and approved model. No model weights are bundled.
- Reviewed against [REVIEW.md](REVIEW.md), including loopback routing, proposal validation, exact-source Play approval, transaction failures and offline runtime. The simulated providers and reviewed native test script are separate evidence from real model output.

## Stage 07 kickoff — 2026-11-29

Verified Stage 06 checkpoint `a7afecf`. Stage 07 is active. Added the [implementation plan and acceptance matrix](docs/stages/07-plan.md) and linked its [draft manual guide](docs/stages/07-manual.md). Provider and editor implementation remain pending.

## Stage 06 gate — 2026-11-29

- The user confirmed M06-01 through M06-03 and explicitly stated that Stage 06 passed. Reviewed the narrative scope, prior review, manual evidence and Git diff. No open Stage 06 gate blockers remain.
- The Windows gate run `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 71 passed and one sandbox skip in 35.28 s. The Windows junction check passed separately with permission in 0.18 s.
- The authorized checkpoint is the commit titled “Approve Stage 06 narrative runtime.”

## Stage 06 manual results — 2026-11-29

The user passed M06-01 and M06-02 on Windows. Their M06-03 terminal output matched the expected broken-fixture diagnostic, naming `find_key` and `missing_node`. Full M06-03 acceptance remains pending.

## Stage 06 manual handoff — 2026-11-29

- Implemented versioned story graphs, chapters and objectives, flag conditions, dialogue and subtitles, choices and endings, simulation-timed actions, native scene transitions, and separate atomic saves and chapter checkpoints.
- Windows x64, CPython 3.13.7 and Panda3D 1.10.16. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 71 passed and one sandbox junction skip in 33.13 s. The unchanged junction check passed separately at the Stage 05 gate. Native tests exercised both endings, room event delivery, the Dispatch scene and HUD, pause, save and checkpoint restore. Graph tests verified invalid references, structural reachability, conditions, persisted timers and revision rejection.
- Launched `.venv\Scripts\python.exe -m loreengine.gameplay --story --save-dir <scratch-slot>` on Windows and closed the native window with exit 0. Repeated with `--resume`, a corrupt explicit save and a valid Dispatch checkpoint. The launcher logged checkpoint recovery, started the Dispatch scene and exited 0. Panda3D logged a foreground-window warning in both automation launches. The broken-reference fixture named `find_key` and `missing_node` and exited 2.
- Reviewed against [REVIEW.md](REVIEW.md), including scene teardown, old launcher behavior, checkpoint validation, dependency changes and prior regressions. `git diff --check` exited 0 with line-ending warnings. No new dependencies. Physical play and save/resume acceptance remain in the [manual guide](docs/stages/06-manual.md).

## Stage 06 plan review — 2026-11-29

Verified Stage 05 checkpoint `b82995b`. Stage 06 is active for planning. Prepared the [narrative runtime plan and acceptance matrix](docs/stages/06-plan.md) and linked the [draft manual guide](docs/stages/06-manual.md). Implementation awaits the user's plan review.

## Stage 05 gate — 2026-11-29

- The user passed M05-01 through M05-07, confirmed the close-up camera retest, and explicitly stated “i approve the stage 5 now.”
- Reviewed the native gameplay, prior review, release-gate documentation and diff. The Windows gate run `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 65 passed and one sandbox skip in 34.05 s. The junction check passed separately with permission in 0.10 s. Windows accepted the WAV playback call, and audibility was not separately reported. No open Stage 05 gate blockers remain.
- The authorized checkpoint is the commit titled “Approve Stage 05 first-person gameplay.”

## Stage 05 manual retest — 2026-11-29

The user confirmed the close-up camera fix on Windows and reported that the rest of the demo still worked. Manual acceptance is 7/7. The latest automated run passed 65 checks, with the known junction check skipped in the sandbox and previously verified separately. Stage 05 is ready for explicit approval.

## Stage 05 close-up visual follow-up — 2026-11-29

- The user passed M05-01 through M05-07 on Windows and reported that walls and the closed door clipped out of view at contact distance while still blocking movement.
- Reproduced the rendering change using the default one-meter camera near plane. Set the room camera's depth range to 0.05–60 m. Added two native framebuffer regression cases that walk into solid surfaces and compare the corrected view against the old near plane. Bullet collision is still asserted at contact.
- `.venv\Scripts\python.exe -m pytest -q tests/integration/test_gameplay.py` exited 0 with 8 passed in 6.33 s. The full Windows suite `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 65 passed and one sandbox junction skip in 31.31 s. That junction regression previously passed separately. `git diff --check` exited 0 with line-ending warnings.
- Manual results remain 7/7. Close-up visual confirmation on the user's desktop and stage approval remain pending.

## Stage 05 manual handoff — 2026-11-29

- Implemented the standalone first-person room with a native Bullet capsule, raycast prompts, key inventory, a sliding locked door, exit trigger, note, light switch, flashlight, HUD and pause.
- Windows x64, CPython 3.13.7 and Panda3D 1.10.16. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 63 passed and one sandbox junction skip in 34.73 s. That unchanged junction regression passed separately during the Stage 04 gate. The six new tests covered gravity, wall and door collision, pause, range and occlusion, duplicate-pickup prevention, the complete key-to-exit route, note and switch state, native HUD and flashlight framebuffer contrast, and valid imported WAV cues.
- Ran `.venv\Scripts\python.exe -m loreengine.gameplay`, found the named window and sent native `WM_CLOSE`. Exit 0, no traceback. Panda3D warned that it could not confine the cursor in the automation session. The gameplay code also recenters the pointer, and physical mouse capture remains a manual check. A separate smoke check called the SDK's Windows playback backend for the generated key WAV. Windows accepted it with exit 0, and audibility remains part of M05-03.
- The first full regression run hit a Windows access violation during the Stage 04 Inspector Return-key test. The field had been destroyed while Qt was dispatching its event. Deferred field destruction until dispatch ends, verified the editor and gameplay tests together, then reran the full suite successfully.
- Reviewed against [REVIEW.md](REVIEW.md). `git diff --check` exited 0 with line-ending warnings. No new dependencies. Original room cues and geometry have a [fixture license](docs/stages/05-fixture-license.md). The [Stage 05 guide](docs/stages/05-manual.md) is ready for M05-01 through M05-07.

## Redistribution follow-up — 2026-11-29

Recorded the Cg and native dependency work in the [Stage 09 export gate](docs/stages/09.md#gate) and the final payload review in the [Stage 10 release gate](docs/stages/10.md#gate). This finding affects external redistribution and remains open. It does not block local Stage 05 development. No code changed.

## Stage 05 plan review — 2026-11-29

Verified Stage 04 checkpoint `560e80d`. Stage 05 is active for planning. Prepared the [first-person gameplay plan and acceptance matrix](docs/stages/05-plan.md) and linked the [draft manual guide](docs/stages/05-manual.md). Implementation awaits review as requested.

## Stage 04 gate — 2026-11-29

- The user passed M04-01 through M04-05 and explicitly stated “stage 4 is approved.” The example's continued rotation after landing is expected behaviour. No open Stage 04 gate blockers remain.
- Reviewed the Stage 04 scope, prior review, exact-source trust boundary, native cleanup and Git diff. The Windows gate run `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 57 passed and one sandbox skip in 31.47 s. The temporary junction regression ran separately with permission and passed in 0.11 s. Audible WAV output remains unverified.
- The authorized checkpoint is the commit titled “Approve Stage 04 Python SDK.”

## Stage 04 manual results — 2026-11-29

The user explicitly passed M04-01 through M04-05 on Windows. The cube stopped falling when it collided with the ground and continued rotating. The example applies a heading change on every simulation step during Play, so this is expected. Stage approval remains pending.

## Stage 04 manual handoff — 2026-11-29

- Implemented the public behaviour SDK, scalar inspector properties, entity and runtime services, session-scoped timers/events, and native Bullet collision/trigger callbacks. Added script attachment, highlighted source editing, diagnostics, and approval of exact compiled source before Play.
- Windows x64, CPython 3.13.7, Panda3D 1.10.16, PySide6 Essentials 6.8.3. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 57 passed and one skip in 28.69 s. The skipped Windows junction check passed separately at the Stage 03 gate. A04-01 and A04-02 verified lifecycle, unsubscribe/cancel, overrides, module cleanup and reload, and callback exception isolation. A04-03 exercised the public entity, transform, input, impulse, velocity and light APIs and native Bullet contact and overlap transitions. A04-04 exercised the real Qt review dialog, saved overrides, source editing, Play/Stop restoration, syntax error reporting and replay.
- Ran `.venv\Scripts\python.exe -m tools.stage04_fixture <fresh-directory>` and confirmed the printed project and script paths. Launched `.venv\Scripts\python.exe -m loreengine.editor` and closed the named Stage 04 window with native `WM_CLOSE`. Exit 0, no traceback, known offscreen framebuffer warning.
- Reviewed against [REVIEW.md](REVIEW.md), including source containment, exact-source approval, prior project reopen behavior and native scene cleanup. No new dependencies. Audible Windows WAV output remains unverified. The [manual guide](docs/stages/04-manual.md) and [SDK reference](docs/sdk/README.md) are ready.

## Stage 04 kickoff — 2026-11-29

Verified Stage 03 checkpoint `ef676ca` and marked Stage 04 active. Added the [SDK plan and acceptance matrix](docs/stages/04-plan.md) and linked the [draft manual guide](docs/stages/04-manual.md) from the manual record. SDK implementation and Stage 04 tests are pending.

## Stage 03 gate — 2026-11-29

- The user confirmed last-project reopening and stated “stage 3 is approved.” All three manual checks passed. Reviewed the Stage 03 scope, prior review, portability evidence and Git diff.
- Windows CPython 3.13.7 gate run `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 52 passed and one environment skip in 24.96 s. Reran the skipped junction check with permission using `.venv\Scripts\python.exe -m pytest -q -rs tests/unit/test_asset_paths.py -k directory_link`. Exit 0, one passed in 0.10 s. No open Stage 03 gate blocker remains.
- The authorized checkpoint is the commit titled “Approve Stage 03 assets and projects.”

## Stage 03 manual results and startup follow-up — 2026-11-29

- Recorded user-confirmed passes for M03-01 through M03-03. The user requested adding last-project reopening before approval if it fits the stage. This is an editor preference and leaves project files portable.
- Startup reopens the last successfully opened project through the normal recovery flow. A moved or unavailable project logs the failed path and leaves the default scene usable. A successful manual open records the new location.
- Rechecked the startup change and gate evidence. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 52 passed and one skipped in 35.70 s. The skipped Windows junction case passed separately with permission during the Stage 03 handoff. The new Qt integration test checks first launch, saved project reopening, relocation fallback and remembering the newly opened location. `git diff --check` exited 0 with line-ending warnings.
- The original manual results are 3/3. Approval of the updated Stage 03, its Git checkpoint and Stage 04 remain pending.

## Stage 03 manual handoff — 2026-11-29

- Implemented create/open/save, versioned project and scene JSON, UUID asset records, provenance, local GLB/glTF and PNG/JPEG/WAV imports, asset browser placement and drag/drop, per-instance materials, prefabs, autosave and recovery.
- Windows x64, CPython 3.13.7, Panda3D 1.10.16 and PySide6 Essentials 6.8.3. `.venv\Scripts\python.exe -m pytest -q -rs tests spikes/stage00` exited 0 with 51 passed and one junction test skipped in 24.45 s. With permission to create the temporary Windows junction, `.venv\Scripts\python.exe -m pytest -q -rs tests/unit/test_asset_paths.py -k directory_link` exited 0 with one passed in 0.11 s. Project containment was verified.
- A03-01 covered scene/asset round-trip and invalid versions and IDs. A03-02 covered relocation, missing paths, resource traversal and junction escape. A03-03 used generated GLB/glTF, PNG and PCM WAV files plus Qt drop, native geometry and texture checks, rendered material changes and prefab placement. A03-04 verified recovery and preservation of the last saved manifest on a failed replacement.
- Ran `.venv\Scripts\python.exe -m tools.stage03_fixture .\build\stage03-fixtures` successfully. Ran `.venv\Scripts\python.exe -m loreengine.editor` from the repository root, found the named Stage 03 window and sent native `WM_CLOSE`. Exit 0 with no traceback. The known offscreen framebuffer warning appeared.
- Reviewed against [REVIEW.md](REVIEW.md), including path containment, manifest replacement and Stage 00–02 regressions. `git diff --check` exited 0 with line-ending warnings. Large-file responsiveness and audible WAV output were unverified. The [manual guide](docs/stages/03-manual.md) covers the remaining user acceptance.

## Stage 03 kickoff — 2026-11-29

- Verified Stage 02 checkpoint `eab39d6`. Stage 03 is active. Added the [plan](docs/stages/03-plan.md) and linked the [draft manual guide](docs/stages/03-manual.md) from the acceptance record.
- Implemented project-relative path resolution with forward-slash validation, Windows portability checks and resolved project containment. Missing paths are available to callers for diagnostics.
- `.venv\Scripts\python.exe -m pytest -q -rs tests/unit/test_asset_paths.py` exited 0 on Windows with 13 passed and 1 skipped in 0.37 s. Covered relocation, missing paths and invalid syntax. The directory-junction escape fixture was skipped because the host denied junction creation. Project persistence, imports, editor integration and manual checks remain pending.

## Stage 02 gate — 2026-11-29

The user confirmed that sustained rapid middle-drag no longer reproduced the editor exit and stated “stage 2 is also approved from me.” All six manual checks passed. The Windows gate run `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 with 33 passed in 21.41 s. Reviewed the scope, manual evidence, open findings and Git diff. The rapid-pan blocker is closed. The authorized checkpoint is the commit titled “Approve Stage 02 visual editor.”

## Stage 02 rapid pan follow-up — 2026-11-29

- The user passed M02-01 through M02-06 and reproducibly observed a silent editor exit during sustained rapid middle-drag. This remains a Stage 02 stability blocker until retested. The offscreen framebuffer warning was also observed.
- Changed the viewport to coalesce render requests at a 33 ms minimum interval and use one native RAM readback texture per offscreen output. This bounds native readback work during bursts of mouse events. The original process exit cause was not reproduced in automation.
- Added a Windows Qt stress test with over 100 synthetic pan moves over three seconds. It verifies that the editor stays open, the camera responds, readbacks are rate-limited, and the texture is reused. `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 with 33 passed in 19.69 s. `git diff --check` exited 0 with line-ending warnings. The [physical middle-drag retest](docs/stages/02-manual.md#middle-drag-crash-retest) remains open.

## Stage 02 manual handoff — 2026-11-29

- Implemented the dockable Qt editor, Panda3D viewport, mesh picking, synchronized hierarchy and inspector, axis gizmos, camera navigation, scene commands with undo/redo, console, and isolated Bullet play, pause and stop.
- Windows x64, CPython 3.13.7, Panda3D 1.10.16, PySide6 Essentials 6.8.3. `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 with 32 passed in 16.58 s. A02-01 covered command history and selection. A02-02 checked Qt picking, field focus, resize paint pixels, all three gizmo modes and camera navigation. A02-03 checked create/duplicate/delete history and isolated play including scaled collisions, pause, resume and restoration.
- Launched `.venv\Scripts\python.exe -m loreengine.editor` from the repository root, observed the named Windows window, then sent native `WM_CLOSE`. Exit 0 without a traceback. Panda3D printed the known offscreen framebuffer warning about the unavailable requested back buffer.
- Reviewed the changes against [REVIEW.md](REVIEW.md). Fixed an undo-stack destruction traceback found during the first test run, then reran the tests and launch check. `git diff --check` exited 0 with line-ending warnings. The fixed-size frame and readback cadence are documented in the architecture decisions. Physical mouse behavior, live dock/edge resize and perceived responsiveness await the user's [manual tests](docs/stages/02-manual.md).

## Stage 02 kickoff — 2026-11-29

- Verified Stage 01 checkpoint `4486e3e`. Stage 02 is active. Its [plan](docs/stages/02-plan.md) and [draft manual guide](docs/stages/02-manual.md) define the acceptance checks.
- Added an editor document with validated selection events and Qt command history for transforms. The tests cover selection notification, invalid IDs, undo/redo, no-op edits and replacing redo history after a divergent edit.
- `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 on Windows with 25 passed in 11.65 s. Only the first Stage 02 automated check has been exercised. The editor window, viewport, manipulation tools and isolated play remain pending. Stage 02 changes remain in the working tree.

## Stage 01 gate — 2026-11-29

The user passed M01-01 through M01-04 and stated “I approve the current stage.” The Windows check `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 with 23 passed in 12.03 s. Reviewed the Stage 01 scope, prior review, manual evidence and Git diff. There are no open Stage 01 blockers. The authorized checkpoint is the commit titled “Approve Stage 01 core runtime.” Commercial export remains subject to the separate Stage 00 release findings.

## Stage 01 manual results — 2026-11-29

The user explicitly passed M01-01 through M01-04 on Windows. The demo continued to work after resize, and the user reported that it felt smooth. Manual acceptance is 4/4. Stage approval remains pending.

## Stage 01 manual handoff — 2026-11-29

- Implemented native Panda3D rendering, Bullet rigid bodies, procedural mesh, camera, ambient/directional/point lighting, held keyboard actions, fixed-step timing, logging and context-managed teardown. The demo creates six entities and two rigid bodies.
- Windows x64, CPython 3.13.7, Panda3D 1.10.16. `.venv\Scripts\python.exe -m pytest -q tests spikes/stage00` exited 0 with 23 passed in 9.63 s. A01-01 covered registry and transforms. A01-02 covered gravity, collision, invalid elapsed time, bounded catch-up and reset. A01-03 covered held input, release, constructor failure cleanup and window shutdown. A01-04 sampled the native framebuffer for both demo meshes. The Stage 00 regression suite also passed.
- Launched `.venv\Scripts\python.exe -m loreengine.runtime.demo` twice from the repository root. On both runs, waited for the named window and startup log, then sent native `WM_CLOSE`. Both runs logged shutdown and exited 0. The earlier automation posted close before startup completed and timed out. The final check waits for readiness.
- Reviewed native resource cleanup, renderer/runtime dependencies, transform boundaries and timing limits against [REVIEW.md](REVIEW.md). No new dependency was introduced. `git diff --check` exited 0 with line-ending warnings. Physical keyboard handling and visual acceptance remain with the user's [manual guide](docs/stages/01-manual.md). Stage 01 is awaiting manual acceptance.

## Stage 01 kickoff — 2026-11-29

- Drafted [M01-01 through M01-04 procedures](docs/stages/01-manual.md) and linked them from the acceptance record. Demo launch and camera bindings are pending implementation. Repository instructions now require a manual guide at every stage kickoff.

- Verified Stage 00 checkpoint `61d8b35`. Stage 01 is active. See [plan and acceptance matrix](docs/stages/01-plan.md).
- Implemented the backend-independent scene registry with stable UUIDs, local transforms, parent validation and typed component ownership. Parent removal requires removing its children first. Transforms reject non-finite values and normalize nonzero XYZW quaternions.
- `.venv\Scripts\python.exe -m pytest -q tests/unit spikes/stage00` exited 0 on Windows with 17 passed in 11.39 s, including 5 new scene unit cases and 12 Stage 00 regression cases.
- Stage 01 integration and manual checks remain pending until the native runtime and cube/ground demo exist. Stage 01 changes are in the working tree outside the Stage 00 checkpoint.

## Stage 00 gate — 2026-11-29

- The user passed M00-04 and explicitly stated, “i also approve the stage 00”. Manual acceptance is 4/4. Approval covers the Stage 00 feasibility gate.
- Re-ran `.venv\Scripts\python.exe -m pytest -q spikes/stage00` on Windows. Exit 0, 12 passed in 15.04 s. Reviewed the documented manual outcomes, architecture, license evidence, and Git diff. No unresolved critical blocker remains for local runtime development.
- The stock feasibility executable remains blocked for commercial redistribution due to NVIDIA Cg and unresolved native provenance. The documented Cg-free alternative remains unverified. Clean-machine deployment and production viewport performance remain open.
- The Git commit titled “Approve Stage 00 architecture and feasibility” is the authorized checkpoint.

### Stage 00 manual acceptance update — 2026-11-29

The user confirmed M00-02 passed on Windows with the offscreen Qt viewport. Panda3D reported that the offscreen buffer supplied 32-bit depth and 8-bit RGBA channels without the requested back buffer. The user observed no functional impact. M00-04 and stage approval remain pending.
## 2026-11-29 — Stage 00

- Environment: Windows NT 10.0.26300.0 x64 target, CPython 3.13.7 from its absolute install path. The PATH alias failed to start and `py -3.13` returned exit 1 with no installed Python found. The absolute interpreter successfully created `.venv`.
- Plan and acceptance matrix: [00-plan.md](docs/stages/00-plan.md). Candidate contracts: [DECISIONS.md](docs/architecture/DECISIONS.md). Manual procedures: [00-manual.md](docs/stages/00-manual.md).
- Sandbox install: `.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r spikes/stage00/requirements-dev.txt` initially exited 1 with DNS error 11001. The network-enabled retry with `--retries 0` exited 0. The resolved transitives were added to the dev pins. `.venv\Scripts\python.exe -m pip check` exited 0 with no broken requirements.
- Syntax and whitespace: `.venv\Scripts\python.exe -m compileall -q spikes/stage00` and `git diff --check` exited 0. Git reported line-ending conversion warnings.
- Build command from `spikes/stage00`: `..\..\.venv\Scripts\python.exe setup.py build_apps` with network access. Exit 0, produced the console executable and sample asset under `build/win_amd64`. Warned about `api-ms-win-core-path-l1-1-0.dll` referenced by `python313.dll` and freezer modules `_bootlocale`, `_path.CompleteDirs`, `_path.Path`, `_posixsubprocess`, and `grp`. The relocated launch passed on this host. Compatibility on a separate Windows machine remains unverified.
- Automated suite from root: `.venv\Scripts\python.exe -m pytest -q spikes/stage00`. Exit 0, 11 passed in 17.84 s. Verified pinned imports and Bullet initialization, generated GLB triangle geometry, installed license evidence, native framebuffer and behavior dispatch, invalid CLI argument, actual Windows Qt child ownership, resize, focus and teardown, and frozen launch from an unrelated working directory with a restricted PATH and no Python variables. Removing the copied sample asset triggered the expected startup failure. Automated focus covered the Qt field. Physical keyboard transfer remains manual.
- Payload inspection: `Get-ChildItem spikes/stage00/build/win_amd64 -Recurse -File`, `Get-FileHash -Algorithm SHA256` on the deploy wheel, wheel metadata and Windows file-version inspection. The Panda3D CPython 3.13 Windows x64 wheel SHA-256 was `0e505261bb58d8402d0099c291f1a3459acfdd38f3e7d666e72aa2e1ea5dc46f`. The sample contained Panda3D/OpenGL, NVIDIA Cg, CPython, OpenSSL and Microsoft runtime components. Qt, Bullet and OpenAL were absent from this minimal export.
- Review against REVIEW.md: inspected the disposable probe and tracked changes, verified the actual runtime paths and reran the full suite. No production interfaces or generated gameplay code execution were added. Release blocker: stock export includes NVIDIA Cg, which lacks verified redistribution rights and approval for this project. Reproduce with `Get-ChildItem spikes/stage00/build/win_amd64/cg*.dll`. Expected a candidate payload with an approved inventory. Actual includes two Cg DLLs. Proposed fix is recorded in the architecture decisions. Qt module licensing and full native provenance remain open for commercial distribution. Stage 00 feasibility can be reviewed now, and the generated payload is for local validation.
- Manual results and approval remain pending. Stage 01 is inactive.

## 2026-11-29 — Stage 00 Qt manual follow-up

- The user verified M00-01 launch and M00-03 local standalone behavior. M00-02 failed because the viewport disappeared during resize and text entry could require Alt+Tab. Title close worked. Escape had no Qt close action. The user reported no architecture or license issues so far. See [manual acceptance](MANUAL_TESTS.md) for the user-reported outcomes.
- The extended regression initially reproduced the focus failure: a Qt click left the Panda child HWND as the native focus owner. The Qt host now owns Windows message dispatch, the text field explicitly reclaims native focus on click, and both the field and the viewport handle Escape. The existing Panda3D resize path stayed in place and retained a visible teal framebuffer over three scripted sizes in the regression. Live edge-drag on the user's desktop remains to be checked.
- The `SetForegroundWindow() failed!` warning comes from Panda3D's startup attempt to activate its child window. It also appeared in the automated environment. Track actual input, resize and close behavior during retest. [Panda3D Win32 implementation](https://raw.githubusercontent.com/panda3d/panda3d/v1.10.16/panda/src/windisplay/winGraphicsWindow.cxx)
- Review: rechecked the Qt-only lifecycle, callback teardown and unchanged standalone checkout path. `.venv\Scripts\python.exe -m pytest -q spikes/stage00` exited 0 on Windows with 12 passed in 10.75 s. Verified native child focus, Qt field focus after one click, keyboard behavior, framebuffer checks after resize, and Escape from each target. Manual M00-02 retest remains open.

## 2026-11-29 — Qt enlargement follow-up

- The user confirmed the focus and Escape changes. Enlarging the window still made the card disappear. The concern is presentation of the Win32 child during interactive resize.
- Disabled Qt painting in the viewport host and enabled Win32 child clipping on its HWND so the parent paint region excludes Panda's child. This targets a possible paint overlap. The root cause on the user's desktop remains unconfirmed.
- Review: `.venv\Scripts\python.exe -m pytest -q spikes/stage00` exited 0 on Windows with 12 passed in 9.97 s. Verified child clipping, HWND visibility, framebuffer content at three scripted sizes, and the input regressions. An exploratory desktop capture did not recover the teal pixel reliably in the automation session, so there is no automated evidence of composed desktop presentation. Live enlargement remains the manual acceptance criterion. `git diff --check` exited 0 with line-ending warnings.

## 2026-11-29 — Offscreen viewport alternative

- The user screenshot shows black stripes and repeated field fragments on native child enlargement after the clipping workaround. M00-02 remains failed. Qt now paints the actual Panda3D offscreen frame at a preserved aspect ratio. It scales that frame during resize and reads back new pixels only at startup and on rotation. Qt manages focus and Escape for both controls.
- Rebuilt from `spikes/stage00` with `..\..\.venv\Scripts\python.exe setup.py build_apps`, `PIP_NO_INDEX=1` and `PIP_FIND_LINKS` pointing to the cached wheel directory. Exit 0 with the previously recorded freezer warnings.
- Review: `.venv\Scripts\python.exe -m pytest -q spikes/stage00` exited 0 on Windows with 12 passed in 10.45 s. Tests grabbed the Qt-painted viewport after four scripted sizes, including 1240 × 825, verified the teal frame and layout, verified actual frame changes on Space, and checked typing, both Escape paths and rebuilt standalone launch. `git diff --check` exited 0 with line-ending warnings. Live drag on the user's desktop and production viewport performance remain unverified.
