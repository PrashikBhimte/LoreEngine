# Stage 02 manual acceptance — Visual editor

**Ready for manual testing on Windows.** The launch command and title-bar close have been verified.

## Setup and launch

Use the existing Windows x64 CPython 3.13 virtual environment. If needed, install the pinned packages with `.\.venv\Scripts\python.exe -m pip install -r .\spikes\stage00\requirements-dev.txt`. Run this from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m loreengine.editor
```

Expect **LoreEngine | Stage 02 Visual Editor**, with Hierarchy on the left, Inspector on the right, and Console along the bottom. The [procedural fixture](../../loreengine/runtime/demo.py) has a teal **Falling cube** above a gray **Ground** platform. In authoring mode the cube stays at its starting height. The viewport keeps a 4:3 aspect ratio, so margins can appear when the available space has a different shape.

## M02-01 — Selection

1. Click the teal cube in the viewport. Expect **Falling cube** to be selected in Hierarchy and named in Inspector. Expect colored axis handles on the cube.
2. Click **Ground** in the hierarchy. Expect the handles to move to the platform and the inspector name to change to Ground.
3. Click the viewport background away from both objects. Expect selection to clear.

## M02-02 — Move, rotate and scale

1. Reselect **Falling cube**. Click **Move** in the toolbar. Drag the colored dot at the tip of the X, Y or Z handle a short distance along its line. Expect the cube to move on that axis and the corresponding Position field to update on release.
2. Click **Rotate** and drag a handle tip the same way. Expect the cube to turn and the Rotation fields (heading, pitch and roll) to update. Click **Scale** and drag a handle tip. Expect the cube to stretch along that axis and the Scale field to update.
3. Change a Position value in Inspector and press **Enter**. Expect the viewport to update. Use **right-drag** to orbit, **middle-drag** to pan, and the **mouse wheel** to zoom. Expect the view to change while the transform values stay fixed.

### Middle-drag crash retest

1. Relaunch with `.\.venv\Scripts\python.exe -X faulthandler -m loreengine.editor` so Python can print diagnostics for a fatal error. Hold the middle button and sweep the pointer rapidly back and forth inside the viewport for about 20–30 seconds, then release. Expect continuous panning while held and an editor that stays open and usable.
2. Select a hierarchy row, then close the editor normally. If it exits by itself, run `$LASTEXITCODE` immediately in the same PowerShell session and report the value and any terminal output.

## M02-03 — Undo and redo

1. Record the cube's transform, make two edits, then click **Undo** twice. Expect the edits to reverse in order. Click **Redo** twice and check that the edited values return.
2. Click **Create Cube**. Expect a new orange cube to appear and be selected. Click **Duplicate**, then **Delete**. Expect the copy to disappear. Undo Delete and verify that the same copy returns selected. Relaunch the editor before M02-05 to restore the original fixture.

## M02-04 — Resize

Drag the right and bottom edges outward, then shrink the window. Drag the divider between the viewport and Inspector. Check that the viewport keeps showing a single frame, with no disappearing geometry or duplicated pixels. Click a hierarchy row and an inspector field after the resize to verify both accept input.

## M02-05 — Play, pause and stop

In the fresh fixture, click **Play**, then click **Pause** promptly while the cube is falling. Expect the cube to freeze and edits to be disabled. Click **Resume** and watch the cube land on the platform. Click **Stop**. Expect the cube to return to its initial height and the inspector to become editable. Console should log the play, pause, resume and stop transitions.

## M02-06 — Preserve the authoring scene

Select **Falling cube**, set Position Z to **7** in Inspector, and press **Enter**. Record the position, rotation and scale. Click **Play**, let the cube fall, and click **Stop**. Expect the cube to return to your edited height and the inspector values to match what you recorded. Click **Play** again and expect the cube to fall from that same edited height. Stop and verify **Undo** can still revert your Z edit. Close the editor and expect PowerShell to regain its prompt without a traceback.

Panda3D may print a framebuffer format warning when opening the offscreen viewport. Record it alongside the observed behavior if it accompanies a problem.

Record actual results by test ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
