# Stage 22 manual guide — Authored HUD and story screens

Stage 22 implementation is ready for manual acceptance.

## Setup

Use Windows x64 with the repository virtual environment and a fresh scratch project. From the repository root:

```powershell
$trial = Join-Path $PWD ('build/stage22-manual-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage10_demo $trial
./.venv/Scripts/python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project…**. This fixture contains a brass key, exit, Dispatch choice, and two endings. For an optional standalone export, use the [Windows prerequisites](09-manual.md#setup) and a fresh export destination.

## M22-01

1. Open **Project → Game Presentation… → Story Screens**. Choose **HUD** and **Create Editable Layout**. Move the Objective and Prompt widgets. Select the Crosshair widget and click **Remove**. Keep Inventory and Controls, then save the project. Expect the canvas to show the moved widgets and no crosshair.
2. Reopen Story Screens. Select **Choice**, create its editable layout, move the Choices widget, and change its text color. Select **Ending**, create its editable layout, move Ending Title and Ending Text, and save. Expect all three layouts to persist when the dialog is reopened.
3. Choose **Play → Play Story** and start a new game. Expect the objective to read **Find the brass key**, with no crosshair. Approach the key and expect a prompt with the current Interact key. Pick it up; expect **Unlock the exit** and the key in Inventory. Optionally change Interact in Settings and expect the prompt to show the new binding.
4. Open the exit and enter Dispatch. Wait for the dialogue. Expect the authored Choice layout to show the subtitle and available numbered responses. Choose with Up/Down and Enter, or a number key. If you read the maintenance note, expect the report response; otherwise expect only the quiet exit response.
5. Expect the chosen title and text in the authored Ending layout. Press Esc to reach the game menu. Return to the editor, remove Inventory, save, and reopen Play Story. Expect Inventory to be absent without affecting gameplay.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md). Stage 23 remains pending until you approve Stage 22.
