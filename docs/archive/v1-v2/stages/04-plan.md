# Stage 04 plan and acceptance matrix

Define the public Python behaviour API and its session-owned services. Connect runtime entity lookup, transforms, input, audio, physics and lights through backend-independent handles. Implement exposed properties, lifecycle, timers, events and collision/trigger delivery. Then wire trusted project script attachment, inspector property editing, syntax highlighting and diagnostics into the editor. Reload script modules between play sessions.

Project open and last-project reopening load scene data. Script compilation and review can happen in the editor. Execution starts only in a play session with trusted scripts.

| Check | Required evidence |
| --- | --- |
| A04-01 | Lifecycle ordering, scoped events and unsubscribe, timers, exception isolation and cleanup |
| A04-02 | Typed exposed properties, saved overrides and reload across play sessions |
| A04-03 | Public entity and runtime services plus native collision and trigger dispatch |
| A04-04 | Script attachment, syntax diagnostics and editor integration using the public rotation example |
| M04-01 through M04-05 | User attaches a script, edits speed, plays, checks a syntax diagnostic, fixes and replays |
