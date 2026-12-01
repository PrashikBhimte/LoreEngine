# Stage 14 manual guide — Project settings and music authoring

## Setup

Use Windows 10 or 11 x64 with a working audio output, the existing CPython 3.13 virtual environment and the pinned dependencies. Standalone builds require the cached Windows Panda3D wheel and the target prerequisites from the [export guide](09-manual.md). From the repository root in PowerShell:

```powershell
$trial = Join-Path $PWD ('build/stage14-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage14_fixture $trial
New-Item -ItemType Directory -Path (Join-Path $trial 'exports')
.\.venv\Scripts\python.exe -m loreengine.editor
```

The command prints two scratch `project.json` paths, **Music** and **Comparison**, and writes `music.wav` and `truncated.wav` directly under `$trial`. The Music project includes `scripts/music.py`. LoreEngine grants permission to use, copy, modify and redistribute the generated test WAVs for any purpose. Open either project through **Project → Open Project…**. Use **View → Assets** if the dock is hidden.

## M14-01 — Project settings persistence

1. Open the Music project and choose **Project → Project Settings…**. Replace the version with `bad` and click **OK**. Expect a version error in the open dialog. Set the version to `2.4.0-beta`, developer to `Music Studio`, publisher to `Music Press` and description to two lines of your choice. Set windowed width and height to `960` and `640`. Leave fullscreen unchecked. Click **OK** and **Save Project**.
2. Open the Comparison project and verify that it starts with version `1.0.0`, blank metadata, `1024 × 720` and fullscreen unchecked. Set different metadata, version `3.1.0`, width `800`, height `600` and check **Start in borderless fullscreen**. Click **OK** and **Save Project**.
3. Reopen both projects in turn. Expect each to retain its own values. In the Music project, open **Export Standalone…** and verify **Windowed** with `960 × 640`. Cancel the export dialog. In the Comparison project, open the same dialog and verify **Borderless fullscreen** and disabled windowed dimensions.
4. With the Comparison project open, export **Project scene** into `$trial\exports`. Launch the generated named EXE. Expect one game window with no title bar that fills the primary display at its current resolution. Press **Esc** or **Alt+F4** to quit. The desktop display mode should stay the same.

## M14-02 — Music import and reviewed playback

1. Open the Music project. Click **Assets → Import WAV…** and pick `music.wav`. Enter `LoreEngine` as Author, `tools/stage14_fixture.py` as Source, `Stage 14 fixture permission` as License and `Use and redistribution allowed` as Redistribution rights. Expect one new `music (audio)` entry with the provenance and an audio UUID.
2. Click **Preview WAV**. Expect a four-second melody. While it plays, click **Stop Preview** and verify it stops. Click **Copy Audio ID** and keep the UUID for the next step. Import `truncated.wav` with the same provenance. Expect a truncated-data error and the asset list to retain only `music (audio)`.
3. Select **Falling cube** in Hierarchy, click **Attach Script…** in Inspector and select the Music project's `scripts/music.py`. Paste the copied UUID into `audio_id`, press **Enter**, and save the project. Reopen it, reselect the track, and verify the UUID stays the same.
4. Click **Play**. Read the script in **Review project scripts → Show Details**. If you approve the exact source, select **Run Trusted Scripts**. Expect the melody to start, become quieter near 2 seconds, return to full volume near 4 seconds, stop near 6 seconds, then play once from about 7 to 11 seconds. For the pause retest, replay and click **Pause** while the melody is audible. Wait at least seven seconds. Expect silence and a frozen scene throughout the pause. Click **Resume** and expect the melody and scene to continue from their paused positions. Click **Pause** again while music is playing, then click **Stop**. Expect silence and the authoring viewport to return. Click **Play** once more to verify the track starts from the beginning.
5. From **Project → Export Standalone…**, select **Project scene**, leave `960 × 640` and choose `$trial\exports` as the destination parent. Accept the same source through the review prompt if shown. After the build completes, close the editor and launch the Music project's named EXE. Expect a windowed game and the same music sequence. Relaunch and close with **Esc** or **Alt+F4** while the music is playing. Expect playback to stop when the game closes.
6. In the export folder, open `licenses/asset-credits.json` and verify the track's provenance. In `sbom.json`, verify `system_audio` identifies Windows XAudio2 2.9 and shows `bundled: false`.

## M14-03 — Initial settings and rename

Use a new empty folder under the scratch trial, for example `$trial\new-project`.

1. Choose **Project → New Project…** and select the empty folder. Expect **New Project Settings** with a suggested name, version `1.0.0`, blank metadata and `1024 × 720` windowed defaults. Click **Cancel**. Expect the previous project to stay open and the selected folder to remain empty.
2. Repeat and enter a unique name, version `3.0.0`, developer `Retest Studio` and a `960 × 640` windowed size. Click **Create Project**. Reopen the new `project.json` without doing a separate save. Expect the entered values to be present in **Project Settings**.
3. From **Project Settings**, change **Project name** to another unique name and click **OK**. Expect the title to update immediately. Reopen the same `project.json` and verify the new name. Check that **Export Standalone…** previews the new EXE name and that the metadata and display defaults from step 2 are still present.

Record actual outcomes in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
