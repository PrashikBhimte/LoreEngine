# Stage 15 manual guide — Authored scenes and single-window loading

## Setup

Run from the repository root in PowerShell. Use Windows x64 and the repository's `.venv`. For the standalone build, use the pinned wheel and Windows target prerequisites in the [export guide](09-manual.md).

```powershell
$trial = Join-Path $PWD ('build/stage15-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage15_fixture $trial
New-Item -ItemType Directory (Join-Path $trial 'exports')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open each printed manifest using **Project → Open Project…**. The fixture prints paths for the authoring project, the missing-destination project, the retry project and the retry project's Dispatch model.

## M15-01 — Edit both demo rooms

1. Open `authoring\project.json`. In **Project → Scenes**, expect **Maintenance (Startup)** and **Dispatch**. Choose **Dispatch**, select **Dispatch desk** in the hierarchy, and set **Position (m) → X** to `1.6` in the Inspector. Press Enter and choose **Project → Save Project**.
2. Open **View → Story Tools → Graph** and click `cross`. Its `exit_entered` edge should display **Destination: arrival → Dispatch**. Select `arrival`. Expect **Chapter scene** to display **Dispatch**.
3. With Dispatch active, choose **Project → Scenes → Set Current as Startup Scene**. The Story Tools validation should report that the story opens in Maintenance. With `arrival` still selected, click **Set as Story Start**. Save and reopen the project. Expect Dispatch to open first, with the desk at X `1.6` and Play Story enabled.
4. Restore the opening for M15-02. Choose **Project → Scenes → Maintenance** and **Set Current as Startup Scene**. Select `find_key` in Story Tools and click **Set as Story Start**. Save and reopen. Expect Maintenance to open first. Switch to Dispatch and verify the desk is still at X `1.6`.

## M15-02 — Load and transition in one window

1. In the authoring project, choose **Play → Play Story**. Expect a single game window with a loading view, followed by Maintenance. A small scene can complete loading in a few frames.
2. Use **WASD** and the mouse to reach the west pedestal. Aim at the brass key and press **E**. Press **F5** after picking it up and wait for **Story saved**. You can also press **Esc**, then **S** to save from Pause, and **Esc** to resume. Once the save is confirmed, use **E** to open the exit and walk straight through into the corridor. Expect the loading view in the same window, the key still in inventory, and the Dispatch desk shifted to the right. Press **1** when offered **Leave quietly**. Expect **Quiet Exit**.
3. Press **F9** and expect Maintenance to reload at the saved pose with the key collected. Press **F8** and expect Dispatch to reload at chapter arrival. Expect one window through both loads. Use **Q** at the ending or close the window from its title bar.
4. Choose **Project → Export Standalone…**. Select **Project story**, use the scratch `exports` directory as **Destination parent**, and choose **Build test export**. Use the Microsoft x64 runtime option if the target has that prerequisite. Expect the console to report completion and the named game folder to contain its EXE, `game.json`, and `game\project.json`.
   If Windows briefly denies the last folder rename, the exporter retries publication automatically and records the attempts in the `.build.log` in the destination parent. If it still fails, keep that log with the console message for the retest.
5. Copy the full named game folder to a fresh location and run its EXE. In Maintenance, read the note at the east pedestal with **E** and dismiss it with **Esc**. Collect the west key, unlock the door and walk through. Expect the same window and shifted Dispatch desk. Press **2** for **Report the maintenance note**. Expect **Report Filed**. Relaunch and repeat without reading the note to confirm **Quiet Exit** in the export.

## M15-03 — Handle transition failure

1. Open `missing-target\project.json`. In **View → Story Tools → Validation**, expect `chapter dispatch scene: unknown reference` with the missing UUID. Expect **Play Story** to be disabled. Attempt a **Project story** export using the scratch `exports` directory and check the console for the validation instruction. Expect the build to be blocked.
2. Open `retry\project.json` and start **Play → Play Story**. Wait for Maintenance. Open a second PowerShell window and use the exact Dispatch model path printed by the fixture tool.

   ```powershell
   $model = '<printed Dispatch model path>'
   Move-Item -LiteralPath $model -Destination "$model.held"
   ```

3. Return to the game and use **Esc** if it paused on focus loss. Collect the key, unlock the door and walk through. Expect **Could not load scene** with a missing model diagnostic and **R Retry / Q Quit**. Resize or move the window and confirm it responds.
4. Restore the file, focus the same game window and press **R**. Expect Dispatch with the pyramid visible and a fresh chapter checkpoint. Press **1** for **Quiet Exit** and **Q** to quit.

   ```powershell
   Move-Item -LiteralPath "$model.held" -Destination $model
   ```
