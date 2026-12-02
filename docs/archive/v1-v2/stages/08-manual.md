# Stage 08 manual acceptance — Advanced authoring

## Setup

Use Windows x64, CPython 3.13, and the existing LoreEngine virtual environment. Run these commands in PowerShell from the repository root. Each fixture uses a new scratch folder.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\spikes\stage00\requirements-dev.txt
$trial = Join-Path $PWD ('build/stage08-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage08_fixture (Join-Path $trial 'room')
.\.venv\Scripts\python.exe -m tools.stage08_fixture (Join-Path $trial 'broken') --broken
.\.venv\Scripts\python.exe -m loreengine.editor
```

Open `room\project.json` under `$trial` using **Project → Open Project**. Use **View → Story Tools** or **View → Scene Tools** to show the corresponding dock. Drag the top edge of the Story Tools dock upward if you need more room, and use the graph scrollbars to reach lower rows. There is no Ollama setup for these checks.

Use **Play → Play Story** for narrative gameplay. Save from the Project menu first. Click the game window if necessary and use **Esc** to resume if it opens paused. Use its title-bar close button to return to the editor. Alt+Tab pauses gameplay while you inspect the debugger.

## M08-01 — Connect story nodes

1. Open the **Graph** tab. Select `find_key` and choose `key_collected` in its edge selector.
2. Click **Connect to node**, then click `cross`. Hover the link to confirm it names `cross` as the destination. **Validation** should list `unlock` as unreachable.
3. Use **Edit → Undo**, then **Redo**. Verify the target changes back to `unlock`, then to `cross`.
4. Save, reopen the same project, and verify that the link still leads to `cross`.
5. Connect `key_collected` back to `unlock` and save before M08-02.

## M08-02 — Inspect live story flags

1. Launch **Play Story**. Alt+Tab to the editor. **Debugger** should show chapter `maintenance`, node `find_key`, objective `key`, and `read_note` false.
2. Return to the game and resume. Walk to the **NOTE** on the east side of the room. Aim at it until the **Read note** prompt appears, then press **E**. Alt+Tab to the debugger and check that `read_note` is true.
3. Return to the game and close the note with **Esc**. Walk to the **KEY** on the west side, aim at it, and press **E**. Check that the debugger shows node `unlock`, objective `door`, and `key` in `completed`.
4. Optional timer check. Open the exit with **E** and walk through it. Near the start of Dispatch, the debugger shows the `arrival` countdown. When it completes the node changes to `response`.
5. Close the game.

## M08-03 — Apply and undo an atmosphere preset

1. Open **Scene Tools**, select **Cool mist**, and click **Apply atmosphere**. The viewport should show a cooler, hazier room. The panel should read `Fog 0.09 · Light ×0.83`.
2. Use **Edit → Undo** once and verify that **Default atmosphere** and the previous appearance return. Redo and confirm the mist returns.
3. Orbit for a few seconds with the right mouse button held and check that **Editor viewport** shows measured FPS and milliseconds per frame. Let the viewport sit for a few seconds and expect the status to return to **idle**.
4. Save and reopen. Confirm the mist remains applied. Launch **Play Story** and check for the same cool mist in the room. Close the game.

## M08-04 — Verify broken-link diagnostics

1. Open `broken\project.json` under `$trial`. In **Graph**, look for a red stub on `find_key`. **Play Story** should be unavailable.
2. In **Validation**, click the finding that names `find_key / key_collected` and `missing_node`. The graph should show and select `find_key`.
3. Click **Connect to node**, then click `unlock`. The red stub and missing-target finding should clear, and **Play Story** should become available. The repair can be undone.

## M08-05 — Find entities by component

1. Reopen the main `room` fixture. In **Scene Tools**, type `boxmesh` and verify matching rows list `BoxMesh`.
2. Type `brass key`. Click the result and verify **Brass key** is selected in Hierarchy and displayed in Inspector.
3. Switch to the broken fixture from M08-04 and search for `atmosphere`. The list starts empty. Apply **Cool mist** and verify the Atmosphere entity appears. Undo and verify the result disappears. Reopen the main room for M08-06.

## M08-06 — Edit dialogue and objectives

1. In the main `room` project, select the `response` card. Open **Dialogue**. Set **Subtitle / dialogue** to `Dispatch: Pick a report.`. Select the `leave` choice, set **Choice label** to `Leave the facility`, and click **Apply dialogue**. Select the `report` choice and verify its required flag is `read_note`.
2. Open **Objectives**. Select `decision`, set **Objective text** to `Choose what to tell Dispatch`, leave the selected node assigned to `decision`, and click **Apply objectives**.
3. Undo and redo the objective edit. Save, reopen, select `response`, and verify the new text in both tabs.
4. Launch **Play Story**. Pick up the key, open the exit and walk through it. When Dispatch presents the choices, verify the edited objective, dialogue, and **Leave the facility** label. Close the game.

## M08-07 — Author and play a cinematic

1. In the main `room` project, select `find_key` in **Graph** and open **Sequencer**. Type `Opening shot` in **New sequence name**, then click **New sequence**. This creates a four-second shot with two camera keyframes and one cue.
2. In **Camera keyframes**, change the second frame’s X from `2` to `3`. In **Subtitle cues**, change **Subtitle** to `Maintenance room arrival`. Click **Apply timeline**. Undo and redo once to verify the previous and revised cue text.
3. Scrub to around 1 second, then past 2 seconds. The camera should move between poses. The revised subtitle should be visible before 2 seconds and clear afterward.
4. Click **Preview**. Verify continuous camera movement. Click **Stop** during preview and verify the authoring camera returns to its prior orbit view.
5. Click **Assign to node**. Verify the status names the sequence, then save and reopen. Select `find_key` and verify the assignment plus the edited camera and subtitle values.
6. Launch **Play Story**. The opening shot and subtitle should play before first-person movement becomes available. Pause during the shot if desired and verify it resumes from the same point. After the shot, verify you can walk and look around.

Report the actual result for each ID. The acceptance record is in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
