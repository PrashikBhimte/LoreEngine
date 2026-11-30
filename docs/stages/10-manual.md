# Stage 10 manual acceptance — The Last Room

## Setup

Run from the repository root in PowerShell. Use Windows x64, the existing pinned CPython 3.13 development environment and the cached Panda3D wheel from Stage 09. Start Ollama on the development host and run `ollama list` to confirm `qwen2.5-coder:1.5b`. For offline standalone testing, use Windows with the [Microsoft Visual C++ v14 x64 prerequisite](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/) installed.

```powershell
$trial = Join-Path $PWD ('build/stage10-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
Join-Path $trial 'export'
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `room\project.json` via **Project → Open Project…**. Save work in this scratch project. The printed `export` path should be unused before exporting.

## M10-01 — Create and reopen a scene edit

1. Choose **Edit → Create Cube**. Select it and move it to the side of the room with the transform controls. Leave the door, key, note and corridor clear. Verify the added entity appears in Hierarchy and the viewport.
2. Save the project and reopen it. Verify the cube and transform persist, then delete the test cube and save again before testing the door.

## M10-02 — Generate a real AI proposal

1. Show **View → Local Assistant**, wait for **ready**, and select **Exit door** in Hierarchy.
2. Enter “Require the brass key before opening the exit door. Show Locked if the key is missing.” Click **Generate proposal**. Expect the full diff for the selected door. Report a timeout, invalid response or selection mismatch if it occurs.

## M10-03 — Review, approve and play

1. Inspect the full source and attachment target. Verify that `on_interact` checks `context.has_item("brass")`, calls `context.open_door()` only with the key, and displays a locked message otherwise. Apply a suitable diff using **Apply reviewed diff**, then save.
2. Choose **Play → Play Story**. Review the exact source again if the editor asks. At the exit, press **E** before picking up the key. Expect the lock message and a closed door. Collect the brass key from the west pedestal, return to the exit and press **E**. Expect the door to open with an audible cue. Close the play window.

## M10-04 — Export the demo

1. Save Project, then use **Project → Export Standalone…**. Select **Project story**, set 960 × 640, and enter the fresh `export` folder printed during setup.
2. Enable **Require Microsoft's x64 runtime on the target**. Choose **Build test export** and review any source approval prompt. Verify the console reports successful export, and the folder contains `LoreEngineGame.exe`, `sbom.json`, `licenses\` and `WINDOWS-PREREQUISITES.txt`. The build log is in the parent folder.

## M10-05 — Play the export offline

1. Close the editor, quit Ollama and disconnect networking. Copy the complete export to a local folder on the target and open `LoreEngineGame.exe`. Click the window and use **Esc** to resume if necessary. Verify the opening objective and foggy room.
2. Collect the key with **E** and listen for its cue. Press **F5**, walk away, then press **F9**. Verify the player position, key and objective resume from the save. Unlock the door, listen for its cue and walk through. Choose **Leave quietly** in Dispatch and verify **Quiet Exit**.
3. Close and relaunch the game. Read the maintenance note on the east pedestal using **E**, dismiss it with **Esc**, then collect the key and exit. Choose **Report the maintenance note** and verify **Report Filed**.

## M10-06 — Record outcomes

1. Record each check's actual result and any graphics, audio, AI, save or launcher issues in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
2. Compare any differences with [demo release notes](10-release.md). Report the target Windows version and whether the test was on a VM.
