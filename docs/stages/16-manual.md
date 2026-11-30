# Stage 16 manual guide — Game menus, openings and save slots

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage16-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the named export from the scratch project for standalone checks. Any special legacy, failure or corrupt-slot fixture setup is planned and will be supplied at implementation.

## M16-01 — Author and preview game screens

Customize the opening, loading and menu, plus About, Credits and Licenses for a demo copy. Preview in the editor and open the export. Verify the approved content appears before gameplay and shipped notices can be opened.

## M16-02 — Save, autosave and reload

Start from the menu, save at two distinct points and trigger an autosave. Return to the menu and load each, verifying the expected position and story state. Relaunch and repeat. Test the corrupt-slot fixture and verify other saves still load.

## M16-03 — Navigate and quit

Pause, resume, return to the menu, start a new game, and quit from the menu. Verify cursor/input behavior at each step and that gameplay waits for player selection on launch.
