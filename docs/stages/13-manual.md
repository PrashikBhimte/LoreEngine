# Stage 13 manual guide — Nested hierarchy and reusable asset packages

Draft. The checks below depend on planned features. The editor and demo fixture commands are existing entry points. Verify fixture paths, control names and any additional fixture commands before handing off for acceptance.

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage13-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project**. Create additional scratch projects only where the check calls for them. Use the redistributable model fixture documented in the [Stage 03 guide](03-manual.md).

## M13-01 — Nested hierarchy

Create Building and Room groups and place a door under Room. Move Room into Building in the tree and verify the door stays in place. Undo and redo, try parenting Building under Door, then save and reopen. Verify the tree and rejected cycle.

## M13-02 — Reuse inside a project

Save Building as a prefab. Place two copies. Move one door and verify the original and other copy are unchanged. Verify the copies retain hierarchy, relative transforms and supported internal references.

## M13-03 — Transfer between projects

Export a nested prefab containing a model with documented reusable rights. Import into another scratch project, place it, save and reopen. Verify the model, hierarchy and provenance. Try an incomplete package or an asset lacking reuse rights and verify the operation reports the reason without partial import.
