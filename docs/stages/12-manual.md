# Stage 12 manual guide — Project names and named Windows exports

## Setup

Use Windows x64, the repository's existing CPython 3.13 virtual environment and disposable projects. For M12-03, use the pinned Panda3D wheel and Windows prerequisites in the [Stage 09 guide](09-manual.md). Run from the repository root in PowerShell.

```powershell
$trial = Join-Path $PWD ('build/stage12-manual-' + [guid]::NewGuid())
$first = Join-Path $trial 'source-one'
$second = Join-Path $trial 'source-two'
$legacy = Join-Path $trial 'Legacy Atrium'
$exports = Join-Path $trial 'exports'
New-Item -ItemType Directory -Path $first, $second, $exports | Out-Null
.\.venv\Scripts\python.exe -m tools.stage10_demo $legacy
$manifest = Join-Path $legacy 'project.json'
$legacyData = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
$legacyData.schema_version = 1
$legacyData.PSObject.Properties.Remove('name')
$legacyData.PSObject.Properties.Remove('project_id')
[IO.File]::WriteAllText($manifest, ($legacyData | ConvertTo-Json -Depth 100))
$first, $second, $manifest, $exports
.\.venv\Scripts\python.exe -m loreengine.editor
```

The fixture uses The Last Room scene and story with a v1-format project manifest. If any check name is already registered in your editor, use an available suffix and apply it consistently. The catalog can retain names for projects whose source folders have moved.

## M12-01 — Create and reject duplicates

1. Choose **Project → New Project…**, then select `source-one`. Accept the suggested **Untitled** or the available numbered variant. Verify the title bar shows the accepted name.
2. Choose **Project → New Project…** and select `source-two`. Enter the first name in lowercase. Expect a duplicate warning and an available Untitled variant when prompted again.
3. Try `CON` and `My Game.`. Expect validation warnings. Accept the generated available name. Verify the second project's title and confirm both scratch folders contain their own `project.json`.

## M12-02 — Rename and reopen

1. Choose **Project → Open Project…**, open `source-one\project.json`, then choose **Project → Rename Project…** and enter `Atrium Trial`. Verify the title changes immediately. Choose **Save Project**, close the editor and relaunch. Verify the scene and new title using the original source folder.
2. Open `source-two\project.json` and try renaming it to `Atrium Trial`. Verify the duplicate warning. Cancel and verify the second project keeps its previous name.
3. Open the printed `Legacy Atrium\project.json`. Accept the suggested name or an available variant. Verify the room appears and the title shows that name. Reopen the manifest and verify the room and new name persist.

## M12-03 — Name and launch an export

For a retest, restart the editor with the launch command above and reopen the migrated demo project from M12-02. You can reuse the existing scratch fixture and its export parent if it has no prior game folder.

1. Keep the migrated demo open. Choose **Project → Export Standalone…**. Select **Project story**, set 960 × 640, choose the printed `exports` folder as **Destination parent**, and enable **Require Microsoft's x64 runtime on the target**. Click **Build test export**. Expect **Export complete** in the console.
2. In File Explorer, open the generated game folder inside `exports`. Verify the folder and EXE both use the accepted name and the payload includes `sbom.json`, `licenses` and `WINDOWS-PREREQUISITES.txt`. Open `sbom.json` and verify the named EXE is listed with generated provenance.
3. Repeat the export with the same parent. Expect the existing-folder error. Confirm the previously built files remain present. Close the editor and launch the EXE. Verify its window title matches the project and the room starts.

## M12-04 — Custom and default EXE icons

Restart the editor using the setup launch command. Open the migrated demo from M12-02. Use a square PNG logo between 32 × 32 and 256 × 256 pixels, up to 1 MiB. A 256 × 256 image gives the best coverage across Explorer icon sizes. To make a bright magenta scratch icon, run this from the repository root with `$trial` from setup:

```powershell
$icon = Join-Path $trial 'Game Icon.png'
.\.venv\Scripts\python.exe -c "import sys; from panda3d.core import Filename, PNMImage; image=PNMImage(256,256); image.fill(1,0,1); assert image.write(Filename.fromOsSpecific(sys.argv[1]))" $icon
$custom = Join-Path $trial 'icon-export'
New-Item -ItemType Directory -Path $custom | Out-Null
```

1. Open **Project → Export Standalone…**, choose **Project story**, set **Destination parent** to `$custom`, and use **Choose icon…** to select the PNG. Build with the same runtime option as in M12-03.
2. Open the new named export folder in File Explorer using medium or large icons. Verify the EXE shows the selected artwork. Launch it and verify the game starts.
3. Compare with the earlier M12-03 export, or make a fresh export to another parent and leave **Game icon** blank. Verify it shows the previous default application icon.
