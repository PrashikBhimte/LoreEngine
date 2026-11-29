# Stage 00 manual acceptance procedures

Use an interactive Windows x64 desktop with 64-bit CPython 3.13. From the repository root in PowerShell, run the following. If the Python launcher cannot discover your installation, replace the first line with the equivalent command using the full path to the installed interpreter.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r spikes/stage00/requirements-dev.txt
Push-Location spikes/stage00
..\..\.venv\Scripts\python.exe setup.py build_apps
Pop-Location
```

The fixtures are the procedural teal card in `spikes/stage00/probe.py`, `sample.txt` and `behavior.py` in the same directory.

## M00-01 — Native and embedded windows

1. Run `.\.venv\Scripts\python.exe spikes/stage00/probe.py` from the root. Expect a window titled LoreEngine Stage 00 with a teal card on a dark background. Close it.
2. Run `.\.venv\Scripts\python.exe spikes/stage00/qt_probe.py`. Expect the same card within the Qt window above an editable text field. The title says “Qt offscreen viewport” and Qt displays the actual Panda3D-rendered frame.

## M00-02 — Resize, focus and close

1. With the Qt window open, drag the right or bottom edge outward until the window is roughly twice as wide or tall. Shrink and restore it. Check during the drag and after release. Expect one centered teal card and one text field, without black stripes or repeated fragments. The view can have margins as it preserves the render aspect ratio. Repeat at your normal display scaling.
2. Click the field and type `alpha beta`. Expect the field to show the space and the card to hold its orientation. Click the viewport and press Space twice. Expect the card to rotate in two steps. Return to the field and type again.
3. With the field focused, press Escape. Relaunch, click the viewport, and press Escape again. In both cases the Qt host and viewport should close and PowerShell should regain its prompt without a traceback.
4. Relaunch and close from the title bar. Expect the same clean exit. Run the native probe again and verify Escape exits.

## M00-03 — Standalone sample

From the repository root, copy the Windows payload into a fresh directory and launch from its parent.

```powershell
$trial = Join-Path $PWD ('build/manual-' + [guid]::NewGuid())
New-Item -ItemType Directory $trial
Copy-Item -Recurse spikes/stage00/build/win_amd64 (Join-Path $trial 'sample')
Push-Location $trial
& .\sample\loreengine-stage00.exe
Pop-Location
```

Expect the same card and Space behavior as the native probe. The standalone sample contains only the native runtime window. File Explorer also opens a console for this console build. Close and check `$LASTEXITCODE` for 0. If a clean Windows machine without Python is available, repeat with the copied `sample` folder there and record which environment you used.

## M00-04 — Design and licensing review

1. Read `docs/architecture/DECISIONS.md`. Check the module boundaries, scene data and script lifecycle against `GOALS.md`.
2. Read `THIRD_PARTY.md` and compare the candidate versions and evidence with `PROGRESS.md`. Check that the Qt and AI boundaries are clear and that unresolved native terms remain listed.
3. Record agreement or specific issues. For each manual ID, report actual result, OS build, GPU, scaling, date and any screenshot or log in `MANUAL_TESTS.md`. Leave approval pending until you intend to approve Stage 00.
