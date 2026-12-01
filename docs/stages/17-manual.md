# Stage 17 manual guide — In-game display, audio and controls

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage17-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the named export from the scratch project for standalone checks. Any special legacy, failure or corrupt-slot fixture setup is planned and will be supplied at implementation.

## M17-01 — Fullscreen and resolution recovery

Open a standalone build with fresh player preferences on displays with different supported resolutions. Verify fullscreen and a supported startup resolution within the authored maximum on each display. Verify that the selectable resolutions respect that maximum. Switch to a lower resolution and windowed mode, then relaunch and verify persistence. Decline a further change by letting the timer expire and verify the last accepted mode returns.

## M17-02 — Audio and input controls

During play, change master, music and effects volume and verify audible results independently. Remap movement and interaction, try a conflict, and adjust sensitivity. Relaunch and verify accepted settings, then reset and verify authored defaults.

## M17-03 — Author and export settings defaults

Set different display, audio and control defaults in a scratch project and preview its settings screen. Build and launch with a fresh player profile. Verify the exported defaults and that player changes do not write into the editor project.
