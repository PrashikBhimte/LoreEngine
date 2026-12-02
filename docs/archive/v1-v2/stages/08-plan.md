# Stage 08 plan and acceptance matrix

Stage 08 builds on the Stage 06 narrative runtime and the existing Qt editor. The user authorized planning it ahead of Stage 07 acceptance while Ollama and the model download. Stage 07's live inference, manual checks and approval remain pending.

## Proposed implementation

1. **Story Graph.** Add a dockable visual graph for the project's `story.json`. Use the Stage 06 node and edge IDs. Connect event, timed and choice edges visually. Route edits through the editor's undo history and save them as versioned JSON. Retain the existing runtime format so approved Stage 06 graphs still load.
2. **Validation.** Reuse the runtime's graph validation rules. Highlight broken links in the graph and list the owning node and missing target in a Validation dock. Selecting a finding should reveal the affected node. Keep an invalid draft editable and require a valid graph for Story Play.
3. **Narrative debugger.** Launch the project's saved story in the existing gameplay process. Stream bounded, read-only state snapshots back to the editor for the current chapter, node, objectives, flags and timers. Verify the state against real gameplay events such as reading the maintenance note. Keep the editor responsive while Play is active.
4. **Dialogue and objective editors.** Select a story node to edit its subtitle or dialogue, choice labels and conditions. Edit objective text and assignments through a dedicated objective list. Keep both editors synchronized with the graph, validate references and support undo, save and reopen.
5. **Component search.** Filter scene entities by component type or entity name. Select a result to reveal the entity in Hierarchy and Inspector. Refresh results when entities or components change.
6. **Atmosphere and performance.** Save fog and lighting settings with the project, keep older projects loadable, and apply changes to the Panda3D viewport and Play. Applying a preset should be a single undoable edit. Display measured viewport render cadence and frame time with the measured surface identified.
7. **Cinematic sequencer.** Add a timeline for named sequences with camera pose keyframes and timed subtitle cues. Support editing keyframe times and values, scrubbing, playback, stop and undo. Keep preview camera state separate from the authored scene and restore the editor view when preview stops. Persist sequences in project data, validate references and time ranges, and provide a story action that starts a sequence in Play. Verify one complete authored sequence in the scratch room.

| Check | Required evidence |
| --- | --- |
| A08-01 | Load a Stage 06 fixture, connect nodes, edit dialogue and objectives, undo/redo, save and round-trip the graph |
| A08-02 | Report missing targets and unreachable nodes, highlight the owning link, and prevent Story Play with invalid data |
| A08-03 | Native Story Play publishes objective and flag transitions to the editor without contacting Ollama |
| A08-04 | Component search matches by type and name, tracks scene changes, and selects the correct entity |
| A08-05 | Dialogue and objective edits synchronize with the graph, survive save and reopen, and support undo |
| A08-06 | Preset apply/undo, native fog and lighting updates, and measured viewport statistics |
| A08-07 | Cinematic track serialization, interpolation, cue timing, scrubbing, undo, validation, and native story playback |
| M08-01 to M08-07 | User verifies graph edits, live flags, atmosphere, diagnostics, component search, dialogue and objectives, and cinematic authoring and playback |
