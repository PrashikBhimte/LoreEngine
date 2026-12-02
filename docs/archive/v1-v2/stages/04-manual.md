# Stage 04 manual acceptance — Python SDK

**Ready for manual testing on Windows.** Use a scratch project for the source edits.

## Setup

Use the Windows CPython 3.13 virtual environment with the existing Stage 00 development requirements. Run from the repository root in PowerShell:

```powershell
$trial = Join-Path $PWD ('build/stage04-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage04_fixture $trial
.\.venv\Scripts\python.exe -m loreengine.editor
```

The fixture command prints the paths for `project.json` and `scripts/rotate.py`. In the **LoreEngine | Stage 04 Python SDK** window, open that `project.json` via **Project → Open Project…**.

## M04-01 — Attach the rotation script

Select **Falling cube** in Hierarchy. In Inspector under **Behaviour**, click **Attach Script…** and choose the scratch project's `scripts/rotate.py`. The script path and `speed` field should appear, with a default of `45.0`.

## M04-02 — Edit the speed

Replace `speed` with `90` and press **Enter** to commit. Save with **Ctrl+S**, select Ground, then reselect Falling cube. Expect `90.0` in the field.

## M04-03 — Play the script

Click **Play**. The first run shows **Review project scripts**. Expand **Show Details**, review `scripts/rotate.py`, and select **Run Trusted Scripts** if you approve that source. The cube should rotate as it falls. Click **Stop** and check that it returns to the authored position and orientation. The inspector should still show `90.0`.

## M04-04 — Check a syntax diagnostic

With Falling cube selected, click **Edit Script…**. Check that Python keywords and strings are highlighted where present. Delete the final colon from `def on_update(self, seconds):`, click **Save**, then click **Play**. Expect Console to display a diagnostic containing `scripts/rotate.py`, a line and column, and `expected ':'`. The editor should stay in authoring mode.

## M04-05 — Fix and replay

Open **Edit Script…**, restore the colon, and save. Click **Play** again. If the saved bytes differ from the previously approved version, review and approve the updated source. Confirm rotation resumes with the saved speed. Stop and close the editor.

Record actual outcomes by ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
