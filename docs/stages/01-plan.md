# Stage 01 plan and acceptance matrix

Start with a backend-independent scene registry and validated local transforms. Then bind scene entities to native Panda3D nodes and Bullet bodies. Add a camera, three light types, input actions, bounded fixed-step physics, logging and deterministic teardown. Use a procedural cube and ground to exercise the runtime without asset dependencies.

| Check | Required evidence |
| --- | --- |
| A01-01 | Unit tests for stable UUIDs, parent references, component uniqueness, finite transforms and registry cleanup |
| A01-02 | Bullet integration test for gravity, ground collision and restart from initial state |
| A01-03 | Input mapping and lifecycle integration tests, including held keys, shutdown and relaunch |
| A01-04 | Live Panda3D render smoke test for the procedural mesh, camera and lights |
| M01-01 to M01-04 | User launches demo, moves camera, observes cube collision, closes and relaunches |

The scene uses meters, right-handed Z-up coordinates and local XYZW quaternions. Stage 01 uses the previously tested pinned Panda3D wheel for local development. Commercial export remains a separate gate.
