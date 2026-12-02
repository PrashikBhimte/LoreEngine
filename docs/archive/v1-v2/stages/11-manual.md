# Stage 11 — Editor appearance and preferences

Stage scope comes from the v2 kickoff chat. Run these checks on `codex/v2`. The v1 release is available at commit `dee5b03` on `main`.

## Setup

Use Windows, the repository's existing `.venv` with PySide6 Essentials and Panda3D, File Explorer, and a PDF viewer. From the repository root:

```powershell
.\.venv\Scripts\python.exe -m loreengine.editor
```

Use the built-in falling-cube scene on a fresh session. If startup reopens a project, create a disposable copy of the built-in scene with the command below, then use **Project → Open Project** and select the printed `project.json` path. Record your current appearance choices if you want to restore them afterward.

```powershell
.\.venv\Scripts\python.exe -c "from pathlib import Path; from uuid import uuid4; from loreengine.assets.project import Project; from loreengine.runtime.demo import make_demo_scene; path = Path('build') / ('stage11-manual-' + uuid4().hex[:8]); path.mkdir(); Project.create(path, make_demo_scene()); print(path.resolve() / 'project.json')"
```

## M11-01 — Theme and toolbar

1. Choose **Edit → Preferences → Restore Defaults**, then **OK**. Inspect the hierarchy, inspector, console, menus and Preferences dialog. Expect readable controls and visible keyboard focus. See M11-05 for the dark palette check.
2. Hover over Create Cube, Move, Rotate, Scale and Play. Expect descriptive tooltips. Click Create Cube, then Undo. Expect the new entity to appear and disappear. Select the original falling cube, then switch Move, Rotate and Scale. Expect the active toolbar button and viewport handles to change.
3. Click Play and then Pause while the cube is falling. Expect the cube to freeze, Pause to disable, and the play symbol to read **Resume simulation** on hover. Resume and expect motion to continue. Click Stop and expect the cube to return to its authored height. If the cube reaches the ground before Pause, stop and try again.

## M11-02 — Branding in Windows

1. Close the editor. From the repository root, generate the shortcut:

   ```powershell
   & .\tools\create_editor_shortcut.ps1
   ```

2. Open the repository's `build` folder in File Explorer and use medium or large icons. Expect **LoreEngine Editor** to show a mint hexagonal L mark. Double-click it and expect the editor to launch.
3. Compare the mark in Explorer, the editor window, and **Help → About LoreEngine**. Expect the same mark in each location. The Explorer entry is a shortcut to this checkout and needs regeneration if the checkout moves.

## M11-03 — Preferences

1. Open **Edit → Preferences**. Select **LoreEngine Light**, **Courier New**, and **14 pt**, then choose **OK**. Expect the interface to become light and its text to change immediately.
2. Close and relaunch the editor using either command above. Open Preferences and expect the same three values.
3. Choose **LoreEngine Dark** and **9 pt**, then choose **Cancel**. Expect the light theme and 14 pt text to remain active. Reopen Preferences and verify those values.
4. Choose **Restore Defaults** and **OK**. Expect LoreEngine Dark, the system interface font and 10 pt text to return.

## M11-04 — About and licensing

1. Open **Help → About LoreEngine**. Expect the mark, **LoreEngine Editor 2.0.0-dev**, and a short description.
2. Open **Help → Licenses**. Expect the third-party notices by default, including Panda3D and Qt entries. Select `LICENSE_POLICY.md`, then `Bullet-2.84.txt`. Expect each document's text to appear in the read-only viewer.
3. Select `NVIDIA-Cg-3.1.0013.pdf` and click **Open File**. Expect the bundled PDF to open in the Windows PDF viewer. Close the viewer and the Licenses dialog.

## M11-05 — Revised dark palette

1. Launch the editor using the setup command. In **Edit → Preferences**, choose **LoreEngine Dark** and select **OK**.
2. Select **Falling cube** in the hierarchy. Open a menu and hover over an item. Expect near-black panels, charcoal controls, gray selection backgrounds, and readable light text.
3. Open **Help → About LoreEngine**. Expect the same mint hexagonal L mark.
