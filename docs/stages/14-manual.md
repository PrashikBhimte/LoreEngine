# Stage 14 manual guide — Project settings and music authoring

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage14-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the PCM WAV fixture documented in the [Stage 03 guide](03-manual.md).

## M14-01 — Project settings persistence

Set version, developer, description and display defaults in two scratch projects. Save and reopen each. Verify independent values and validation for malformed entries.

## M14-02 — Music import and reviewed playback

Import and audition a licensed PCM WAV. Use the reviewed fixture behavior to start and stop the track in editor play and standalone; verify the audio and that it stops on teardown. Verify malformed WAV import reports an error and leaves the asset list intact.
