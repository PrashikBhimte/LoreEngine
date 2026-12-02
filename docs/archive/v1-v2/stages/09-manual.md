# Stage 09 manual acceptance — Standalone export

Use a local test export for these checks. The commercial payload review is still pending.

## Setup

Run from the repository root in PowerShell with the existing Windows x64 CPython 3.13 environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\spikes\stage00\requirements-dev.txt
.\.venv\Scripts\python.exe -m pip download --only-binary=:all: --no-deps panda3d==1.10.16 --dest .\spikes\stage00\build\__whl_cache__\win_amd64_cp313
$trial = Join-Path $PWD ('build/stage09-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage08_fixture (Join-Path $trial 'room')
Join-Path $trial 'export'
.\.venv\Scripts\python.exe -m loreengine.editor
```

The wheel download is only needed when the pinned wheel is absent. The build itself uses the cache. The setup prints the scratch project's manifest and a fresh export path. Keep the export folder name unused before the build.

## M09-01 — Export the demo

1. Use **Project → Open Project…** to open the printed `room\project.json`. Choose **Project → Export Standalone…**.
2. Choose **Project story**, set **Width** to **960** and **Height** to **640**, then paste the printed `export` path into **Output folder**. Click **Build test export**. Resize the editor while it builds. The console should show completion.
3. In Explorer, confirm the output contains `LoreEngineGame.exe`, `game.json`, `game\`, `cues\`, `licenses\`, and `sbom.json`. In its parent folder, verify `export.build.log`. Explorer may display it as `export.build` when extensions are hidden. The stock renderer's `cg.dll` and `cgGL.dll` appear in the export folder and SBOM.
4. Optional negative check. Try the same output path again. It should fail and preserve the first export. After a failed build, use a fresh name to keep the earlier log.

## M09-02 — Launch without the editor or Ollama

1. Close LoreEngine and quit Ollama. Double-click **LoreEngineGame.exe** in the export folder.
2. Expect a narrative room window with the configured client size, the key objective and normal movement. Click into the game and press **Esc** if you need to resume. Use **WASD**, the mouse and **E** to check movement and interaction. Close the game normally.
3. The runtime log is under `%LOCALAPPDATA%\LoreEngine\<id>\runtime.log`. Find the ID in `game.json`. The log should report `Starting story at 960 x 640`.
4. For the audio retest, use the rebuilt export. Listen for a short tone when picking up the brass key, opening the exit after collecting the key, and flipping the light switch beside the exit. The locked door and maintenance note have no cue.

## M09-03 — Verify a clean Windows launch

1. Copy the entire export folder to your clean Windows x64 machine or VM without Python, Panda3D, LoreEngine or Ollama installed. Use a destination path with spaces.
2. Disconnect the target from the network and launch **LoreEngineGame.exe**. Confirm that the game renders, accepts keyboard and mouse input, and closes normally.
3. Record the Windows version, whether the VM had graphics acceleration enabled, and any missing-DLL, graphics, or audio errors. Keep the original candidate available for comparison.

## M09-04 — Play through and verify notices

1. Launch a fresh run. Pick up the brass key on the west pedestal, use **E** at the exit, and walk through it. In Dispatch choose **Leave quietly** and confirm the **Quiet Exit** ending.
2. Relaunch. Read the maintenance note on the east side with **E**, dismiss it with **Esc**, collect the key, and exit again. Confirm that Dispatch offers **Report the maintenance note** and that choosing it reaches **Report Filed**.
3. Open `licenses\` and `sbom.json`. Check that the notices are readable, including the Cg license for this build, and that the inventory lists the executable, native dependencies, project files and notices with hashes. Verify the room's key, door and switch cues if your test system has usable audio.

Report the actual outcome for each ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).

For the release review candidate that uses a separately installed Microsoft runtime, follow the targeted clean-VM retest in [Stage 09 release evidence](09-release-evidence.md). The earlier bundled-runtime manual results remain recorded.
