# Stage 03 manual acceptance — Assets and projects

**Ready for manual testing on Windows.** Use a scratch project for these checks.

## Setup

Use the existing Windows CPython 3.13 virtual environment. If needed, install the pinned editor dependencies with `.\.venv\Scripts\python.exe -m pip install -r .\spikes\stage00\requirements-dev.txt`. From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m tools.stage03_fixture .\build\stage03-fixtures
$trial = Join-Path $PWD ('build/stage03-manual-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $trial
.\.venv\Scripts\python.exe -m loreengine.editor
```

The generated fixtures are `build/stage03-fixtures/pyramid.glb`, `checker.png` and `tone.wav`. They share the [fixture license](03-fixture-license.md). The editor title is **LoreEngine | Stage 03 Assets and Projects**. Use **View → Assets** if the asset dock is hidden.

## M03-01 — Import, place, edit and reopen

1. Choose **Project → New Project…** and select the empty folder printed by PowerShell.
2. In **Assets**, click **Import…** and select `build/stage03-fixtures/pyramid.glb`. Enter **LoreEngine** for Author, **tools/stage03_fixture.py** for Source, **LoreEngine fixture license** for License, and **Redistribution allowed** for Redistribution rights. Confirm the browser shows `pyramid (model)` and those notes.
3. Select `pyramid (model)` and click **Place**. Drag that asset from the browser onto a separate visible part of the platform. Expect two pyramids and two `pyramid` rows in Hierarchy.
4. Select one pyramid. In Inspector, click **Edit Material…**, enter `#4C9FFF` for Tint, and click **OK**. Expect only the selected pyramid to change color.
5. Choose **Project → Save Project** (Ctrl+S), close the editor, and relaunch with the same command. Expect the editor to reopen the last project automatically. Confirm both pyramids return and the tinted one keeps its color.

Optional asset checks within the same scratch project: import `checker.png` and apply it through the Texture field in **Edit Material…**. Import `tone.wav` and click **Preview WAV** to play the short tone. Select a pyramid, click **Save Prefab**, then select the new prefab and click **Place**. Expect an independent instance carrying the source material. Save any edits you want to keep before M03-02.

## M03-02 — Relocate the project

1. Close the editor. In File Explorer, move the entire scratch folder to another location, such as a folder on your desktop. Keep `project.json` and `assets` together.
2. Relaunch. Expect the default scene and a Console warning that the last path could not be reopened. Choose **Project → Open Project…** and open the relocated `project.json`. Expect both pyramids and the saved material to load. The original fixture folder is separate from the project.

## M03-03 — Missing asset warning

1. Close the editor. Inside the relocated scratch project, find `assets/<asset-id>/pyramid.glb`. Use File Explorer with filename extensions visible to rename it to `pyramid.glb.missing`.
2. Relaunch and reopen the relocated `project.json`. Expect **Console** to show `missing model asset: pyramid`. The pyramid rows should still appear in Hierarchy and the ground should still render.
3. Close the project, restore the filename to `pyramid.glb`, and reopen. Confirm the pyramids render again.

Record actual results by test ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
