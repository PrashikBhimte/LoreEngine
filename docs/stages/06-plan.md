# Stage 06 plan and acceptance matrix

Build a deterministic narrative layer for the Stage 05 room. Keep the fixture small so the two endings, checkpoint, and missing-reference warning can be tested in one short session. The release demo remains Stage 10 work.

## Proposed implementation

1. Define a versioned JSON story graph with stable IDs for chapters, objectives, dialogue, choices, conditions, flags, timers, transitions and endings. Use declarative actions. Validate all references before play, report unreachable nodes detectable by traversing the graph, and distinguish validation errors from warnings.
2. Consume the existing key, door and exit events. Picking up the key completes the first objective. Unlocking and crossing the exit moves the player to a short second chapter. Track whether the note was read and use that flag to unlock an evidence dialogue option.
3. Present two endings through explicit choices. The player can leave immediately or, after reading the note, report what they found. Update objective text and show subtitles or choice prompts in the Panda3D HUD. Advance timed story actions on simulation time so Pause suspends them.
4. Save active chapter, node, flags, objectives, pending timer state and the room state needed to resume safely, including key, door and player location. Use versioned atomic writes. Keep explicit saves and chapter checkpoints separate. Reject incompatible graph revisions and let the player recover from the latest valid checkpoint.
5. Add a valid story fixture and a separate broken-reference fixture. Verify both branches, save and resume, checkpoint recovery, and a clear validation diagnostic in the standalone demo.

## Acceptance matrix

| Check | Required evidence |
| --- | --- |
| A06-01 | Graph serialization, invalid references, deterministic choice conditions and statically unreachable node warnings |
| A06-02 | Ordered native gameplay events drive objectives, chapter transition, timed actions, dialogue and both endings |
| A06-03 | Save/load preserves active progress and pending timers. Checkpoint recovery handles invalid or incompatible saves |
| A06-04 | Standalone launch, subtitles and choices, readable validation diagnostics, and prior regressions |
| M06-01 to M06-03 | User reaches two distinct endings, saves and resumes, then checks objective updates and broken-reference diagnostics |
