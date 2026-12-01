# Stage 16 manual guide — Game menus, openings and save slots

## Setup

Use Windows x64 and the repository's `.venv`. Run from the repository root in PowerShell. See the [Windows export prerequisites](09-manual.md#setup) for the cached Panda3D wheel and target runtime.

```powershell
$trial = Join-Path $PWD ('build/stage16-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage16_fixture $trial
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `authoring\project.json` through **Project → Open Project…**. The fixture gives the project a unique name and ID, writes three PNGs to the printed `artwork` directory, creates `authoring\notices\fixture-notice.txt`, and creates the empty `exports` directory.

## M16-01 — Author and preview game screens

1. Use **Assets → Import…** to import each PNG. In **Asset provenance**, enter `LoreEngine` as Author, keep the filename as Source, enter `Stage 16 fixture notice` as License and `Redistribution allowed` for rights.
2. Open **Project → Game Presentation…**. In **Opening**, enable **Show the opening before the main menu**. Set distinct titles and copy in **Opening**, **Menu** and **Loading** and select each matching texture. Enter text in **About**, **Credits** and **Licenses**, and enter `fixture-notice.txt` under **Local notice files**. In **Save Slots**, select **Chapter entry**. Choose **OK**, then **Project → Save Project**. Reopen the project and confirm that the selections and text persisted.
3. Choose **Play → Play Story**. Expect the orange opening artwork and text. Choose **Continue** and expect the green main menu. Open **About**, **Credits** and **Licenses**. Expect the saved text, project version, and texture attribution. Choose **New Game**. Expect the blue loading artwork and loading progress, then Maintenance, all in the same game window.
4. Quit the preview. Use **Project → Export Standalone…**, choose **Project story** and set **Destination parent** to the printed `exports` path. Choose **Build test export**. Copy the complete named game folder to a new directory and launch its named EXE. Expect the same opening, menu and loading art. In **Licenses**, select `fixture-notice.txt` and a shipped engine notice such as `Bullet-2.84.txt`. Expect Windows to open each local file from the relocated game folder in its associated viewer. In **Credits**, **Open asset credits** should open the shipped `asset-credits.json`.

## M16-02 — Save, autosave and reload

1. In **Play Story**, continue through the opening and select **New Game**. Press **Esc**, choose **Save**, and save in **Slot 1**. Select Slot 1 again and expect an overwrite confirmation with **Cancel** focused. Cancel and expect the original save to remain. Back out and resume.
2. Walk to the west pedestal, aim at the brass key, and press **E**. Press **F5** and wait for **Story saved**. Pause and save to **Slot 2**. Expect both numbered slots to show Maintenance and their local timestamps. Resume, aim at the exit, press **E** to unlock it and walk through to Dispatch.
3. Pause and choose **Return to Main Menu**, then **Load**. Expect an autosave and checkpoint for Dispatch, the two numbered Maintenance saves, and a Quick Save. Load Slot 1 and expect the original spawn and an uncollected key. Load Slot 2 and expect the recorded west-side pose with the key in inventory. Load Autosave and expect Dispatch. In gameplay, press **F9** to load the quick save and **F8** to load the Dispatch checkpoint.
4. Quit the preview, relaunch it and confirm the numbered slots still appear. Quit again and corrupt slot 2 in the scratch project using PowerShell.

   ```powershell
   $slot16 = Join-Path $trial 'authoring/.loreengine/story-play/manual-2.json'
   if (-not (Test-Path -LiteralPath $slot16 -PathType Leaf)) { throw 'Create slot 2 in the scratch preview first.' }
   Copy-Item -LiteralPath $slot16 -Destination "$slot16.before-corruption"
   Set-Content -LiteralPath $slot16 -Encoding ascii -Value '{broken'
   ```

   Reopen preview and choose **Load**. Expect a corrupt-save message for Slot 2. Slot 1 and Autosave should still load. Restore the scratch save after the check.

   ```powershell
   Copy-Item -LiteralPath "$slot16.before-corruption" -Destination $slot16 -Force
   ```

5. Test **Off**. In the editor, set **Game Presentation → Save Slots → Autosave** to **Off** and save. With preview closed, capture the last autosave's write time. Launch a new game, collect the key, cross to Dispatch, and quit. The autosave time should be unchanged and the checkpoint should reflect the new chapter entry.

   ```powershell
   $saves16 = Join-Path $trial 'authoring/.loreengine/story-play'
   $autosave16 = Join-Path $saves16 'autosave.json'
   $checkpoint16 = Join-Path $saves16 'checkpoint.json'
   $before16 = (Get-Item -LiteralPath $autosave16).LastWriteTimeUtc
   $checkpointBefore16 = (Get-Item -LiteralPath $checkpoint16).LastWriteTimeUtc
   ```

   After crossing to Dispatch and closing the preview, run both comparisons. Expect both to return `True`.

   ```powershell
   (Get-Item -LiteralPath $autosave16).LastWriteTimeUtc -eq $before16
   (Get-Item -LiteralPath $checkpoint16).LastWriteTimeUtc -gt $checkpointBefore16
   ```

6. Launch the relocated EXE. Expect its Load list to start empty if this is its first run with saves. Create a numbered save, quit and relaunch. Expect the numbered save to be available. Standalone saves are in `%LOCALAPPDATA%\LoreEngine\<project UUID>`. The UUID is the `project_id` in the relocated `game.json`.

## M16-03 — Navigate and quit

1. In the scratch project, disable **Show the opening before the main menu** and save. Reopen **Play Story**. Expect the main menu to appear immediately after project loading. Try **WASD** and expect the game to wait for **New Game** or **Load**. Use Tab or the arrow keys to move the highlight, then Enter to select.
2. Start a new game, move, and press **Esc**. Expect a visible pointer, a Pause menu and frozen gameplay. Choose **Resume**. Expect pointer capture and movement to resume in the same window. If the project plays music, expect it to pause and continue with the scene.
3. Pause and choose **Return to Main Menu**. Expect menu focus and a visible pointer. Choose **New Game** again and expect the original spawn and a fresh inventory. Return to the menu and verify existing entries still appear in **Load**.
4. In the relocated Windows EXE, return to the main menu and choose **Quit**. Expect the game window and process to close. Relaunch and verify the save you made in the EXE still appears.

Record the actual results for M16-01 through M16-03 in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
