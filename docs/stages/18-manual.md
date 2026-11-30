# Stage 18 manual guide — V2 demo and Windows release verification

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage18-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the named export from the scratch project for standalone checks. Any special legacy, failure or corrupt-slot fixture setup is planned and will be supplied at implementation.

## M18-01 — Complete both demo routes

Launch a relocated named export offline on a clean Windows target. Exercise opening, menu, settings, manual saves and autosave. Play both endings and verify the same window remains open through Dispatch.

## M18-02 — Verify upgrade and reuse

Open a v1 fixture in the editor and verify its original scene and story still work. Transfer the demo prefab into a separate project and verify dependencies, provenance and nested structure.

## M18-03 — Inspect the release candidate

Compare the files against the reviewed inventory. Open credits, notices and license files. Record machine details, measured opening/transition timings and any runtime prerequisite used.
