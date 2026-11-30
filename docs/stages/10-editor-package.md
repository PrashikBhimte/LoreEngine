# LoreEngine 1.0.0 Windows editor package

The v1 release follow-up packages the existing editor as a portable Windows x64 folder. Its launcher starts the bundled CPython runtime so editor launch, first-person play, and game export can use the same environment after relocation. The launcher executable and build script are versioned. The generated folder includes third-party binaries and is a local test artifact pending the separate editor redistribution review required by Stage 10.

The package installs Qt and Panda3D as separate runtime files. It uses the existing v1 exporter and ships its audited offline build wheel in the local payload. The launcher starts the bundled interpreter by absolute path, and the interpreter's `python313._pth` file keeps imports inside the package.

## Launch and check

Use Windows 10 or 11 x64 with its .NET Framework 4.x and Microsoft's Visual C++ v14 Redistributable x64. An OpenGL-capable graphics driver is required for the editor viewport. The optional AI assistant still uses a separately installed Ollama server.

1. Open `build\LoreEngine-1.0.0-Windows-x64` in Explorer and double-click **LoreEngineEditor.exe**. Expect **LoreEngine Editor** and a rendered viewport. The package runs without installing Python or activating a virtual environment. To run it from another location, copy the whole folder with its `app` and `python` directories.
2. On a fresh profile, the editor opens the built-in falling-cube scene. If an existing project reopens, use that project without editing it, or open a disposable copy of the editable [Stage 10 demo](10-manual.md). In the falling-cube scene, click **Play**, **Pause**, and **Stop**. Expect to see the cube move, freeze, and return to its authored position.
3. With the disposable Stage 10 demo open, use **Play → Play First-person Room**. Expect a separate playable room window. Close that window and expect the editor to remain open.
4. With the disposable project saved, choose **Project → Export Standalone**, select **Project scene**, choose a fresh output folder, and select **Build test export**. Expect the editor console to display **Export complete** and the output folder to contain **LoreEngineGame.exe**. Run that game and expect its project scene to load.

## Rebuild on the v1 branch

Use the pinned Windows x64 CPython 3.13.7 environment from Stage 00 with [requirements-dev.txt](../../spikes/stage00/requirements-dev.txt) and pip 25.2. The builder needs the audited Panda3D 1.10.16 wheel in the [Stage 09 wheel cache](09-manual.md). Close the editor before working with an existing package, and choose a fresh output folder if the default already exists.

```powershell
.\.venv\Scripts\python.exe -m tools.build_v1_editor
```

The command packages the versioned launcher, production dependencies and the offline game export wheel. It writes `payload.json` with the versions and SHA-256 of each original file. For a fresh alternate location, pass the desired output path after the module name.

To regenerate the versioned launcher itself, use the Windows .NET Framework compiler from the repository root:

```powershell
$csc = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$launcher = Join-Path (Resolve-Path .\release\v1-windows-x64) 'LoreEngineEditor.exe'
$sourceFile = (Resolve-Path .\tools\windows_editor_launcher.cs).Path
& $csc /nologo /target:winexe /platform:x64 /optimize+ /reference:System.Windows.Forms.dll "/out:$launcher" $sourceFile
```

## Verification on 2026-11-30

- Moved the generated package to its final folder and launched it with a system-only PATH, an unrelated working directory, and deliberately invalid `PYTHONHOME` and `PYTHONPATH`. Observed the editor window, the packaged Python, Qt and Panda3D libraries, and a clean exit.
- Opened the editable Stage 10 fixture with the bundled runtime. Verified a rendered editor viewport, received first-person story state from the real child process, exported a project scene using the cached wheel, and launched and closed the resulting `LoreEngineGame.exe` with a system-only PATH.
- Verified 4,566 file hashes for the 374.9 MiB local payload. Its `payload.json` SHA-256 is `c144a896a6431dbabde52a8f8593ae170cde3927ec4cd0da8f75c2939eb56e74`. The committed launcher SHA-256 is `1a4c4d2b1b442bb2e74069982867e73972746d9374f417e2eed589057577d2d5`.
- The package was tested on the development Windows machine with interpreter isolation. A separate clean Windows machine and editor redistribution were outside this verification.
