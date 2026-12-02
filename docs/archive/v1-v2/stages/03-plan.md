# Stage 03 plan and acceptance matrix

Define the portable project path policy and versioned JSON schema first. Add atomic project save and recovery, then import and asset provenance. Integrate the project actions, asset browser, drag-and-drop placement and prefab workflows into the editor.

| Check | Required evidence |
| --- | --- |
| A03-01 | Scene and asset registry round-trip with stable UUIDs, version rejection and duplicate ID rejection |
| A03-02 | Relative paths, traversal rejection, missing asset diagnostics and relocated project loading |
| A03-03 | Local GLB/glTF, texture and audio fixtures with provenance, prefab placement and editable materials |
| A03-04 | Autosave and recovery tests with intact saved file after an interrupted write |
| M03-01 to M03-03 | User verifies import, two instances, material persistence, portability and missing asset diagnostics |
