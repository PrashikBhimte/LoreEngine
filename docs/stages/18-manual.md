# Stage 18 manual guide — V2 demo and Windows release verification

The integrated fixture and local Windows test candidate are available. The user reported all three checks passed and approved Stage 18 on 2026-12-02. Prashik signed off the demo game. The user's manual export found at `build/stage18-manual-f0399077-fbbe-4144-a423-1abb3743cf45/exports/The Last Room V2` has `sbom.json` SHA-256 `7f67c57dcf6dc9ff71c8498e58599eef5987c6832d68f0d7f9361352e90d0d90`. Python behaviors are trusted code: inspect the printed script before approving it in the editor or export flow.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage18-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage18_fixture $trial
.\.venv\Scripts\python.exe -m loreengine.editor
```

If fixture creation stops with a Windows access or sharing error, run the setup again with a **new** `$trial` GUID; the failed folder is partial. Pass `$trial` without a trailing backslash. Prefab import now avoids renaming each newly imported asset directory and retries a transient Windows denial during final directory publication.

Open the printed **Demo project** through **Project → Open Project…**. The fixture also prints a **Reuse project**, a prefab package path, and the music script's exact SHA-256. A local relocated test candidate was produced at `build/stage18-export-a1aabf1a-1793-4eb1-83a0-49aa1c87dd09/test_stage18_relocated_candida0/relocated candidate`. Its `sbom.json` SHA-256 is `999fb029d61a1e53c95bdd69e9528ee88491ca0fe64ad66c6b583b39f5fd7763`. It requires the Microsoft Visual C++ v14 x64 Redistributable, as recorded in `WINDOWS-PREREQUISITES.txt`. If that path is unavailable, build a fresh named candidate from the fixture and record its new SBOM digest before testing; evidence for the old path cannot be reused for new bytes.

## M18-01 — Complete both demo routes

1. Copy the **entire** relocated candidate folder to a clean Windows x64 target without Python. Install the documented Microsoft x64 prerequisite, disconnect networking, then launch the named EXE. Expect the authored opening, main menu and Settings to appear without an editor or network.
2. Start a new game. Pick up the key, open the exit, and enter Dispatch. Expect the same game window to remain open. Choose **Leave quietly** and expect **Quiet Exit**. Repeat from New Game, read the maintenance note before leaving, choose **Report the maintenance note**, and expect **Report Filed**.
3. Use one numbered save slot and Quick Save, then load each. Expect scene, position and story state to restore. Chapter autosave should appear after entering Dispatch. Change a volume or input preference, close and relaunch the game, and expect it to persist. Record the result and the target OS/GPU/prerequisite details.

## M18-02 — Verify upgrade and reuse

1. Create a separate V1-style project with `./.venv/Scripts/python.exe -m tools.stage10_demo <new-directory>` and open it in the editor. Expect the room and story to open without migration errors. Use Play Story and check that its original scene and story still work.
2. Open the fixture's **Reuse project**. Inspect the imported Evidence display prefab: expect a nested Evidence pyramid model, its GLB dependency and reusable provenance. Open the printed prefab package manifest to compare the listed asset and source rights. The original demo project should retain its own nested Evidence display hierarchy.

## M18-03 — Inspect the release candidate

1. Check that every file in the **exact candidate** matches `sbom.json`, including staged `game/presentation.json`, `game/scripts/ambient_music.py`, artwork, model and WAV, and that `licenses/asset-credits.json` names their author, source, license and redistribution rights. The automated local comparison found 59 inventory entries and no unresolved native origin labels. Inspect the Panda3D, Bullet, CPython, OpenSSL and NVIDIA Cg notices. Record any discrepancy.
2. Record target machine details and observed opening and Maintenance-to-Dispatch timings. The development-host sample was 0.149 s to opening, 1.241 s to room and 0.449 s for transition; these are local observations, not a performance guarantee.
3. Review the exact payload and its rights as publisher. Record sign-off only if you approve that specific candidate for release. The Stage 09 sign-off was for a different SBOM and cannot cover this one.

Record the observations in [MANUAL_TESTS.md](../../MANUAL_TESTS.md). Do not infer a pass or release approval from the local automated launch.
