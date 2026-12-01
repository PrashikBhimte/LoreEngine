# Stage 19 manual guide — Authored opening and main menu

## Setup

Use Windows x64, the LoreEngine virtual environment, and a TTF or OTF you have permission to include in a test export. From the repository root, create a fresh scratch project and export parent.

```powershell
$trial = Join-Path $PWD ('build/stage19-manual-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage16_fixture $trial
./.venv/Scripts/python.exe -m loreengine.editor
```

The fixture creates a uniquely named project and the export parent. Open the printed `project.json` through **Project → Open Project…** the first time. Use **Project → Project Catalog…** to reopen a registered project by name. To free an old name, select an entry and choose **Remove from Catalog…**. This keeps its files. To discard an entire project folder, use **Move to Recycle Bin…**. Open another project first if the old project is active. Use the [Windows export prerequisites](09-manual.md#setup).

## M19-01

1. In **Assets → Import…**, choose the font and enter its author, source, license, and redistribution terms. In **Project → Game Presentation… → Opening**, enable the opening and give it a title. On **Opening Layout**, click **Create Editable Layout**. Drag the Continue button to one side and use **Edit** to rename it.
2. In **Menu Layout**, click **Create Editable Layout**. Choose the imported font. Move **New Game** to the left and **Settings** to the right. Select **Settings** and move it earlier in keyboard order. Add a label and a button linked to **About**. Change a button's text size and focus color.
3. Click **OK**, save, and reopen the project. Expect artwork selection, font, widget positions, labels, actions, and keyboard order to persist. Choose **Play → Play Story**. Use Enter to continue from the opening, Tab to move focus, and the mouse to click the About button. Expect the authored screens and action routing. Use **New Game** to enter Maintenance in the same window.
4. Use **Project → Export Standalone… → Project story** and choose the scratch `exports` parent. Copy the complete named game folder to a fresh location and launch the EXE. Expect the same font, placement, keyboard order, and actions. Return to the main menu and quit.
5. Back in the editor, remove the only Quit button and click **OK**. Expect a validation message. Cancel the unsaved change.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
