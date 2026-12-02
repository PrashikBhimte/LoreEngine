# Stage 06 manual acceptance — Narrative runtime

**Ready for manual testing on Windows.** Use a scratch save directory.

## Setup

Use the existing Windows CPython 3.13 virtual environment. From the repository root in PowerShell:

```powershell
$trial = Join-Path $PWD ('build/stage06-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m loreengine.gameplay --story --save-dir $trial
```

Expect **LoreEngine | Stage 06 Narrative Room** with **Chapter 1 | Maintenance room**. The [valid story graph](../../examples/narrative/room_story.json) uses the Stage 05 key, door and note. Aim and press **E** to interact. **Esc** closes an open note or toggles Pause, and **Q** quits from Pause or an ending. Use the same `$trial` across relaunches when testing save and resume.

## M06-01 — Reach two endings

1. Collect the brass key from the left pedestal, unlock the exit and walk through it. Expect a new scene titled **Chapter 2 | Dispatch**, a short subtitle, then a choice. Press **1** for **Leave quietly**. Expect **Quiet Exit**.
2. Quit with **Q** and run the setup launch command again without `--resume`. Read the note on the right pedestal with **E**, then close it with **Esc**. Collect the key and walk through the exit. At Dispatch, press **2** for **Report the maintenance note**. Expect **Report Filed**.

## M06-02 — Save and resume

1. Collect the key, unlock the exit and reach Dispatch. Wait for the choices, then press **F5**. Expect **Story saved**. Close the window.
2. From the same PowerShell session, run:

   ```powershell
   .\.venv\Scripts\python.exe -m loreengine.gameplay --story --save-dir $trial --resume
   ```

   Expect Chapter 2, the same viewpoint, brass key in inventory, and the same choice menu. Continue to an ending.
3. Press **F8** to reload the chapter checkpoint. Expect to return to Dispatch arrival and see the initial subtitle and choices again. **F9** loads the explicit F5 save.

## M06-03 — Verify objectives and graph diagnostics

1. In a fresh story, expect objectives in this order: **Find the brass key**, **Unlock the exit**, **Walk through the exit**, then **Decide what to tell dispatch**.
2. Close the current window and run the separate [broken-reference fixture](../../examples/narrative/broken_story.json):

   ```powershell
   .\.venv\Scripts\python.exe -m loreengine.gameplay --story .\examples\narrative\broken_story.json
   $LASTEXITCODE
   ```

   Expect a terminal diagnostic naming `find_key` and `missing_node`, and exit code `2`. Relaunch with the valid fixture to confirm normal startup.

Record the actual results by ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
