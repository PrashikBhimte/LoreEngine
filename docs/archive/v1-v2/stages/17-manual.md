# Stage 17 manual guide — In-game display, audio and controls

## Setup

Use Windows x64, the repository's existing Python virtual environment and a scratch project. For a standalone check, use the Stage 09 Windows build environment and target prerequisites in the [export guide](09-manual.md). Run from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage17-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage10_demo (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open the printed `project.json` through **Project → Open Project…**. Set a **Story maximum width** and **Story maximum height** under **Project → Project Settings…**. Choose limits that allow two resolutions listed by your display. If testing standalone, create an empty export parent, then use **Project → Export Standalone… → Project story**. Launch the named EXE. Editor preview uses **Play → Play Story**.

## M17-01 — Fullscreen and resolution recovery

1. Open the standalone build with fresh preferences. Expect fullscreen at a supported resolution within the authored maximum. When no fullscreen mode fits the cap or the driver rejects it, expect a usable window within the cap.
2. Open **Settings → Display → Choose resolution**. Check the listed resolutions against the cap. Select a lower mode, choose **Keep**, then choose **Switch to windowed** and **Keep**. Relaunch and expect the accepted mode.
3. Try another display change and wait 12 seconds. Expect the previous mode to return in the same game window. Repeat on another display if available.

## M17-02 — Audio and input controls

1. Start **New Game** and open **Esc → Settings → Audio**. Change the three volume controls. Use the room's key, light switch and door effects to compare master and effects. To hear the music bus independently, use a project with reviewed looping music from the [Stage 14 fixture guide](14-manual.md). Music resumes when you resume play.
2. Open **Settings → Controls → Bindings** and change **Move forward** to I and **Interact** to R. Try assigning I twice and expect a conflict. Change **Look sensitivity**, resume, and aim at an interactable object. Expect the prompt and HUD help to show R. Press E and expect no interaction, then press R and expect the interaction to work. Repeat with a mouse button if desired.
3. Relaunch and verify the settings persist. Choose **Reset audio and controls** and verify the authored controls and levels return.

## M17-03 — Author and export settings defaults

1. In **Project → Gameplay Defaults…**, set an identifiable volume, sensitivity, and binding. In **Project → Game Presentation… → Settings**, enter a custom title and text. Save the project.
2. Launch **Play Story**, open Settings and verify the authored title, levels and binding. Build and launch Project Story from a new scratch project ID to verify the exported defaults with fresh player preferences.
3. Change a player volume in the EXE. Reopen **Gameplay Defaults…** in the editor and expect the authored value. Preview stores its player preferences in `.loreengine/story-play/player-preferences.json`. The EXE uses `%LOCALAPPDATA%\LoreEngine\<project UUID>\player-preferences.json`.
