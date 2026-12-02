# Stage 21 manual guide — Authored settings, pause, loading and saves

## Setup

Use Windows x64 and the repository virtual environment. Create the fixtures and start the editor from the repository root.

```powershell
$trial = Join-Path $PWD ('build/stage21-manual-' + [guid]::NewGuid())
./.venv/Scripts/python.exe -m tools.stage15_fixture $trial
./.venv/Scripts/python.exe -m loreengine.editor
```

Open the printed **Retry project** through **Project → Open Project…**. Keep the printed model path for the recovery step. For an optional standalone check, use the [Windows prerequisites](09-manual.md#setup) and a fresh export destination.

## M21-01

1. Open **Project → Game Presentation… → Game Screens**. Choose **Settings**, click **Create Editable Layout**, and move or restyle one slider and the resolution dropdown. The starter template already binds the three volumes, sensitivity, resolution, fullscreen, and gameplay inputs.
2. Create editable layouts for **Confirm Display**, **Pause**, **Loading**, **Loading Error**, **Save Game**, **Load Game**, and **Overwrite Save**. Move the Loading progress widget and the Save Game Action List. Optionally create **About**, **Credits**, **Licenses**, and **Notice Error** layouts. In **Save Slots**, set the count to 4 and enter a custom first-slot label. Click **OK** and save the project.
3. Choose **Play → Play Story → Settings**. Change a volume slider, remap Interact if desired, and choose another resolution or toggle fullscreen. Expect the confirmation view to show time remaining. Let it expire and verify the previous mode returns. Change again, choose **Keep**, and reopen Play Story. Expect the accepted display and control values to persist.
4. Start a game. Expect the authored loading view and actual progress. Pause with Esc. Open Save, select the named slot, and verify a chapter and timestamp appear. Select it again, expect the authored overwrite screen, and cancel. Return to the menu, load the slot, and verify that the scene and saved position are restored.
5. In the scratch fixture, move the printed Dispatch model aside. In Play Story, collect the key, open the exit, and walk into Dispatch. Expect the authored error with Retry, Main, and Quit. Restore the model before clicking Retry. Expect Dispatch to load in the same window.

   ```powershell
   $model = '<model path printed by the fixture>'
   Move-Item -LiteralPath $model -Destination "$model.held"
   # Trigger the transition error before restoring this file.
   Move-Item -LiteralPath "$model.held" -Destination $model
   ```

6. For a compatibility check, save in Slot 4. Close the preview, set the numbered slot count to 2, save, and reopen. Expect the Save list to show two slots and the Load list to retain the previous Slot 4 save. Quick Save, Autosave, and Checkpoint still use their existing paths.

Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
