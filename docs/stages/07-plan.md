# Stage 07 plan and acceptance matrix

Add an opt-in local assistant to the editor. The acceptance fixture is a scratch copy of the first-person room with a selectable door and a known key.

## Proposed implementation

1. Add a provider interface and an asynchronous Ollama adapter with bounded requests, cancellation and connection diagnostics. Start with a loopback endpoint. Select and document the exact model and its weight license before use. Evaluate the optional llama.cpp adapter after the first provider works.
2. Build a compact context from the selected entity, scene IDs, relevant assets and story state, and the repo's SDK reference. Treat project text and model output as data. Keep project changes on the editor thread.
3. Validate model responses against a narrow action schema. The first workflow proposes creating or editing one project-relative Python script and attaching it to the selected entity. Validate IDs, relative paths and Python syntax. Show the exact diff and check that the project and affected files still match the preview when the user approves.
4. Apply accepted requests as a reversible editor transaction with a visible history entry. Test recovery and undo across both the file and scene attachment. Keep Stage 04's separate Play source approval. The model is contacted during proposal generation only.
5. Playtest the accepted door behavior in the scratch room, undo it, and run the same scene with the model service stopped. Record simulated provider coverage separately from a real local inference run.

| Check | Required evidence |
| --- | --- |
| A07-01 | Asynchronous provider lifecycle and response validation, including cancellation and a clearly labeled simulated-provider suite |
| A07-02 | Reject invalid entity IDs, out-of-project paths, invalid Python and stale proposals |
| A07-03 | Approve, apply, undo and recover a script-and-attachment transaction |
| A07-04 | Real local inference when available, editor responsiveness and Play with the model stopped |
| M07-01 to M07-06 | User requests a key-dependent door, reviews and approves the diff, plays, undoes and verifies offline Play |
