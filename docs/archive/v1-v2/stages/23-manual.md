# Stage 23 manual guide — Python UI SDK and project-owned gameplay

The fixture creates a second, distinct project and copies a Python behavior into its `scripts` folder. Read the script in the editor review dialog before allowing it to run. Python behaviors are trusted code.

## Setup

Windows x64 and the LoreEngine virtual environment. Planned launch commands from the repository root:

```powershell
$trial = Join-Path $PWD ('build/stage23-manual-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage23_fixture $trial
./.venv/Scripts/python.exe -m loreengine.editor
```

Open the printed **Signal Room** project manifest. The fixture also prints the behavior path. It starts with a Script Screen, a scripted exit door, walk speed 4.5, interaction range 3.0 and legacy world signs off. For an optional export use the [Windows prerequisites](09-manual.md#setup) and a fresh export destination.

## M23-01

1. In **Project → Game Presentation… → Story Screens**, choose **Script Screen**. Move the title, body or button and save. Reopen to confirm the layout persists. In **Project Settings**, verify walk speed 4.5, interaction range 3.0 and Legacy signs off.
2. Inspect the printed `scripts/signal_terminal.py` in the editor. It registers `script_1`, reads and writes `signals`, displays the authored screen and opens the door through the SDK. Start **Play Story** and approve this exact source only after reviewing it in **Review project scripts**.
3. Pick up the brass key, face the exit door and press Interact. Expect the authored Signal terminal screen to show **Signals recorded: 0**. Click **Record signal**. Expect the screen to close and the door to open.
4. Press F5 for Quick Save. Return to the main menu and load Quick Save. Expect the Signal terminal screen to show **Signals recorded: 1** on load. Press Esc to close it. This confirms project-owned interaction state survived loading. The door and prior story saves must still work.
5. Edit the script text, save it, and start Play Story again. Expect a new source review request because its digest changed. Cancel the review and expect the modified source not to execute. Restore the original script if you want to repeat the check.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
