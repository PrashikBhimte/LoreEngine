# Stage 13 manual guide — Nested hierarchy and reusable asset packages

## Setup

Use Windows x64 and the repository's existing Python virtual environment. Run from the repository root in PowerShell.

```powershell
$trial = Join-Path $PWD ('build/stage13-manual-' + [guid]::NewGuid())
$source = Join-Path $trial 'room'
$target = Join-Path $trial 'target'
$fixtures = Join-Path $trial 'fixtures'
$package = Join-Path $trial 'Building Package'
.\.venv\Scripts\python.exe -m tools.stage10_demo $source
.\.venv\Scripts\python.exe -c "import sys; from uuid import uuid4; from loreengine.assets.project import Project; Project.open(sys.argv[1]).rename('Stage 13 Room ' + uuid4().hex[:8])" $source
.\.venv\Scripts\python.exe -m tools.stage03_fixture $fixtures
New-Item -ItemType Directory -Path $target | Out-Null
$source, $target, $fixtures, $package
.\.venv\Scripts\python.exe -m loreengine.editor
```

Use **Project → Open Project…** to open the printed source `project.json`. The generated `pyramid.glb` has the [Stage 03 fixture license](03-fixture-license.md).

## M13-01 — Nested hierarchy

1. Use **Edit → Create Group…** twice to create `Building` and `Room`. Select `Building` and set its Inspector X position to 2 so you can distinguish local and world coordinates.
2. Drag **Exit door** onto **Room** in Hierarchy, then drag **Room** onto **Building**. Verify the tree shows **Building → Room → Exit door** and the door stays in the same location in the viewport. Collapse and expand **Building**.
3. Undo the Room move and verify it returns to the root. Redo and verify it returns under **Building**. Try dragging **Building** onto **Exit door** and confirm the console reports a cycle and the tree stays intact.
4. Select **Room** and choose **Edit → Move Selection to Root**. Verify it returns to the root with the door, then undo. Save and reopen the source manifest. Verify all three tree levels and the viewport position.

## M13-02 — Reuse inside a project

1. Select **Building** in Hierarchy. Click **Save Prefab** in **Assets**. Select the resulting **Building (prefab)**.
2. Drag the prefab from **Assets** onto two distinct visible spots in the viewport. Verify the two new instances each contain a **Room** and an **Exit door**. Drag to different spots if they overlap.
3. Expand an instance and change its door's local X position in Inspector. Verify the other copy and original stay in place. Undo the edit and verify that door returns to its starting position.

## M13-03 — Transfer between projects

1. In the source project, click **Import…** in the **Assets** panel. In **Import Asset or Prefab Package**, verify `pyramid.glb` is visible in the generated `fixtures` folder and select it. Enter author `LoreEngine`, source `tools/stage03_fixture.py`, license `Stage 03 fixture license`, and rights `Reusable redistribution allowed`. Select **License permits redistribution as a reusable asset**. Verify `pyramid (model)` appears in **Assets**.
2. Place the model and drag its Hierarchy row onto the original **Room**. Select the original **Building**, click **Save Prefab**, and keep the new prefab selected in **Assets**. Click **Export Prefab Package…** and enter the printed new **Building Package** path. Expect a completion message in Console and a folder containing `prefab-package.json`.
3. Save the source. Create a new project in `$target` using **Project → New Project…** and any available name. Use the same **Assets → Import…** button and select `prefab-package.json` from **Building Package**. On completion, click **Place**. Verify the nested door and model render. Select the imported model asset and verify the author, source, license and reusable permission. Save and reopen the target manifest.
4. Copy the package folder to a separate scratch path in File Explorer, rename its `entity.prefab` to `entity.prefab.missing`, then try importing the copied manifest. Expect a failure and no new entries in the asset list. The original package remains available for retry.

For a picker-only retest, restart the editor and reuse the same fixtures and package. The picker opens with both supported asset files and `prefab-package.json` visible wherever those files exist.

To record reuse permission for an existing licensed asset, select it in **Assets**, then right-click and choose **Edit Provenance…**. Check the reusable redistribution box when the license allows it.
