# Stage 24 manual guide — Game UI migration and export parity

Stage 24 is ready for manual acceptance. The migration is opt in and keeps the existing presentation text and artwork. Python scripts remain trusted code; inspect the source before approving it for Play or export.

## Setup

Use Windows x64, the LoreEngine virtual environment and two scratch projects. From the repository root:

```powershell
$old = Join-Path $PWD ('build/stage24-old-' + [guid]::NewGuid())
$scripted = Join-Path $PWD ('build/stage24-scripted-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage10_demo $old
./.venv/Scripts/python.exe -m tools.stage23_fixture $scripted
./.venv/Scripts/python.exe -m loreengine.editor
```

Open the printed project manifests. The older project has the original default presentation; Signal Room contains the Stage 23 reviewed behavior. Use a fresh export destination and the [Windows prerequisites](09-manual.md#setup) for the standalone check.

## M24-01

1. Open the older project. Choose **Project → Game Presentation…** and click **Create Missing Editable Screens**. Inspect Opening and Main Menu Layout, Game Screens, and Story Screens. Change the menu title or one button color, set **Note** title and text, then save. Reopen the dialog. Expect the edited layouts and copy to persist. The migration should retain any layout you previously customized.
2. Choose **Play → Play Story**. Save a Quick Save, change one music or volume preference in Settings, then close and reopen Play Story. Load the Quick Save. Expect the same scene and position, the saved preference, the migrated UI, and the authored Note text when reading the note. Old save slots should remain available.
3. Open Signal Room. Inspect and approve `scripts/signal_terminal.py`, then choose **Play Story**. Pick up the key, interact with the door, click **Record signal**, save, and reload. Expect the authored Script Screen and restored signal count as in M23-01. Optionally move the Script Screen button before testing to compare the edited layout.
4. Choose **Project → Export Standalone…**, select **Project story**, use a new **Destination parent**, and build the Signal Room export. Approve the same script digest after reviewing it. Expect the named game folder to contain the EXE, `game/presentation.json`, `game/scripts/signal_terminal.py`, and the staged project manifest. Move the entire output folder to another location. Launch the EXE with the [Windows prerequisites](09-manual.md#setup) installed. Repeat the key, terminal action, save and reload flow. Expect the same UI copy, layout, script action and saved count as in Play Story.
5. Check the moved game's `sbom.json` and `licenses/asset-credits.json`. Expect staged image/font assets you imported for UI to appear with their project provenance, and the approved script source to appear with the same bytes. A broken or missing referenced font, image or script approval should stop preflight instead of producing a candidate.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md). Stage 18 release sign-off remains deferred.
