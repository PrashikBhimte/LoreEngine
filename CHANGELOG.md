# Changelog

## Unreleased — V3

- Consolidated the engineering workflow and preserved V1/V2 stage records in an archive. No engine behavior changed.
- Planned V3 Stages 25–31 and retained Stage 32 as a deferred release gate.
- Stage 25: added repeatable native runtime and Qt editor performance benchmarks, dense-scene and saved-project measurements, hardware metadata, provisional quality targets and focused regression coverage. Fixed viewport benchmark sampling after its 120-entry history filled. GPU time and draw calls remain external profiling measurements.
- Stage 26: added opt-in PBR rendering for glTF materials, exposure controls, matching editor/play/game export, and optional PBR runtime license packaging. Existing V2 projects retain Legacy rendering by default.
- Stage 27: added opt-in directional shadow quality, static reflection and key light presets, PBR atmosphere fog, interior reference fixtures and lighting measurements. Legacy rendering remains unchanged.

- Stage 28: added glTF/GLB import diagnostics, advisory asset budgets, distance based model LODs, and static box collision proxies.

- Stage 29: shared repeated box mesh buffers, removed a viewport readback channel conversion, and fixed transform editing for props with static collision proxies.

- Stage 30: added a local asset assistant with reviewed prefab import, procedural finishes, static collision and distance LODs for generated multipart props.

- Stage 31: added trigger volume authoring, camera alignment to the viewport, and collision wireframes in editor Play. Moved Local Asset Assistant to View.

## 2.0.0 — V2

- Added project identity, nested hierarchy and reusable prefabs; authored scenes, game menus, responsive UI, HUD and settings; Python UI SDK and project-owned gameplay; migration and standalone export parity.
- Built a local Windows editor package. Its exact manual relocation checks and redistribution review remain pending; see `ROADMAP.md`.

## 1.0.0 — V1

- Established the native runtime, visual editor, projects and assets, Python SDK, first-person and narrative gameplay, local script proposal assistant, standalone export and The Last Room demo.

Detailed stage evidence, user approvals and historical decisions are under `docs/archive/v1-v2/` and in Git.
