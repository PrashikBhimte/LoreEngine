# Stage 15 manual guide — Authored scenes and single-window loading

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage15-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the named export from the scratch project for standalone checks. Any special legacy, failure or corrupt-slot fixture setup is planned and will be supplied at implementation.

## M15-01 — Edit both demo rooms

Open a scratch copy of The Last Room. Switch between its scenes in the editor, change a visible object in Dispatch, verify the door's destination, and save/reopen. Expect both scenes and the edited destination content to persist.

## M15-02 — Load and transition in one window

Run editor story preview and the standalone build. Observe opening loading, collect the key and cross the door. Verify the same game window remains open, the authored Dispatch change appears and both endings are still reachable.

## M15-03 — Handle transition failure

Play a fixture with a missing destination and verify authoring validation. Run the controlled load-failure fixture and verify the loading view remains responsive and offers a recovery or quit action.
