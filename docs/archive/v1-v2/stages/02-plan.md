# Stage 02 plan and acceptance matrix

Start with an editor document that owns selection and transform history. Add the dockable Qt window, hierarchy, inspector and console. Reuse the Stage 00 offscreen rendering approach for the viewport and verify repaint and focus on Windows. Add picking, orbit/pan/zoom and transform gizmos. Route edits and create/duplicate/delete through undoable commands. Run Bullet play mode against a separate snapshot, with explicit pause and stop controls.

| Check | Required evidence |
| --- | --- |
| A02-01 | Editor document tests for selection, transforms, undo/redo, and branch replacement after undo |
| A02-02 | Qt integration tests for selection synchronization, viewport picking, input focus and resize |
| A02-03 | Editor commands for scene edits and play-state tests for pause, stop and source scene preservation |
| M02-01 through M02-06 | User exercises selection, transforms, history, viewport resize and isolated play |
