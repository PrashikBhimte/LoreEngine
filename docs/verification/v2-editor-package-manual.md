# Version 2 editor package acceptance

This is a release follow-up to the approved Stage 24, not a new feature stage. The package build and automated verification completed on 2026-12-02; the manual checks below have no reported outcome. Report actual manual outcomes to the assistant for recording in `ROADMAP.md`. The original acceptance record remains in `docs/archive/v1-v2/MANUAL_TESTS.md`.

## Prerequisites and fixture

Use Windows 10 or 11 x64 with .NET Framework 4.x, Microsoft Visual C++ v14 Redistributable x64 and an OpenGL-capable graphics driver. Keep the entire `build\LoreEngine-2.0.0-Windows-x64` folder together. Optional local AI needs Ollama. For project checks, use a disposable copy of the Stage 18 editable demo created with `.\.venv\Scripts\python.exe -m tools.stage18_fixture <fresh-build-directory>`; choose a fresh directory under `build` and review any project script before executing it.

## Launch commands

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m tools.build_v2_editor
& .\build\LoreEngine-2.0.0-Windows-x64\LoreEngineEditor.exe
```

The build command needs a fresh output path if the default folder already exists. After building, open the EXE from Explorer or copy the complete folder to another directory and open it there.

Automated package verification: the 2.0.0 payload manifest matched all 4,592 files, the bundled Python imported `loreengine.editor`, Panda3D and PySide6, and the launcher opened a `LoreEngine Editor` window using the bundled interpreter. This host launch does not replace the relocated or clean machine manual checks.

## Manual checks

### M24-R1 — Editor launch and viewport

Open `LoreEngineEditor.exe` in the complete package. Expect the About dialog to show **2.0.0**, a rendered viewport, and no virtual environment activation requirement. Close and reopen it; expect a clean exit and relaunch.

### M24-R2 — Play and authored project

Open the disposable Stage 18 project. Use editor Play, then run the first-person story preview. Expect the authored menu and room to render and transitions to stay in one game window. Close play and expect the editor to remain responsive. Run an approved project script only after reviewing its source and digest.

### M24-R3 — Offline game export

Save the disposable project. Use **Project → Export Standalone** with a fresh destination and the system runtime profile. Expect a named game EXE, inventory, notices and project data. Launch the game from a relocated complete output folder; expect its authored opening/menu and gameplay. Confirm the candidate's inventory and rights before any distribution.

### M24-R4 — Version branches

Run `git branch --list v1 v2 main v3` and inspect `VERSION` on each branch without changing the working tree during this check. Expect v1 to retain the v1 packaging checkpoint, v2 and main to contain the exact v2 release commit, and v3 to begin from that same commit.

## Expected limits

The editor package is a local Windows artifact. The separate clean machine test and editor redistribution review have not been completed for this exact payload. The Stage 18 demo publisher sign-off remains scoped to its recorded game export, not this editor package.
