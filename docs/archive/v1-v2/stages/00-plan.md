# Stage 00 plan and acceptance matrix

Work in an isolated spike directory. Establish a pinned Windows x64 environment, build one deterministic native scene, host it in Qt, freeze it with Panda3D build_apps and run the frozen executable from a separate working directory. Review exact dependency artifacts and record unresolved obligations. Keep the engine design provisional until the stage gate.

| Check | Required evidence |
| --- | --- |
| A00-01 Dependencies | Import native Panda3D and Bullet, GLB importer and Qt Essentials, verify pins and license metadata |
| A00-02 Native | Real graphics window renders the sample, accepts input and exits |
| A00-03 Qt | Native child draws while Qt processes events, resizes, transfers focus and tears down |
| A00-04 Standalone | Build target executable and launch from a different working directory with Python paths cleared, verify bundled asset and dynamic script |
| A00-05 Licensing | Inspect installed license files and distribution inventory, document unresolved native provenance |
| M00-01 to M00-04 | User records window, interaction, standalone and design/licensing acceptance in MANUAL_TESTS.md |

Record each actual outcome and review against REVIEW.md. Stop at Stage 00 pending manual acceptance, any required blocker resolution, and explicit approval.
