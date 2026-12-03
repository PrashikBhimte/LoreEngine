# Architecture and module map

LoreEngine is an offline-capable, Python-scriptable 3D engine for first-person narrative, horror, mystery, escape-room and cinematic games. It uses Panda3D's native renderer and Bullet physics, with a PySide6 editor. The public Python SDK must not expose backend details. The editor, AI provider and Qt are not part of standalone game exports.

| Concern | Main modules | Boundary |
| --- | --- | --- |
| Native scene, rendering, physics, audio | `loreengine/runtime/backend.py`, `scene.py`, `components.py`, `audio.py` | Runtime owns native lifecycle and simulation; scene data is validated before instantiation. |
| First-person game and scene transitions | `loreengine/gameplay/session.py`, `scenes.py`, `loading.py`, `story_mode.py` | Uses runtime and project data; keeps loading and teardown bounded. |
| Public behavior API and approved source | `loreengine/sdk/api.py`, `source.py`, `loreengine/runtime/scripts.py` | Stable SDK contracts; Python scripts are trusted code and must be reviewed before execution. |
| Editor and viewport | `loreengine/editor/window.py`, `document.py`, `viewport.py`, `projects.py` | Qt owns editor interaction, undo/redo and a separate play state; native work must not freeze the UI. |
| Project, assets and authored UI | `loreengine/assets/project.py`, `codec.py`, `paths.py`, `formats.py`, `analysis.py`, `presentation.py`, `screen_layout.py` | Versioned JSON, stable UUIDs, project-relative contained paths, explicit migrations and provenance. Asset analysis is derived and read-only. |
| Narrative and saves | `loreengine/narrative/story.py`, `storage.py`, `cinematic.py` | Deterministic graph/events and versioned, compatible save state. |
| Local AI proposals | `loreengine/intelligence/ollama.py`, `proposal.py`, `loreengine/editor/assistant.py` | Optional local provider; bounded structured output, preview, validation and author approval. No unrestricted filesystem or shell authority. |
| Standalone export | `loreengine/exporter/build.py`, `inventory.py`, `launch.py` | Stage only required runtime, approved scripts and assets; inventory payload, notices and credits. |
| Tests and examples | `tests/unit`, `tests/integration`, `examples`, `tools` | Focused verification and runnable fixtures. |

## Durable contracts and decisions

- Scene coordinates are right-handed, Z up and +Y forward, with meters and XYZW quaternions. Scene and project formats are versioned; IDs remain stable. Validate duplicate IDs, missing references, parent cycles, non-finite transforms, and path escape before loading.
- Preserve legacy projects, UI layouts, preferences and saves through explicit migrations. Preview and exported games should use the same runtime behavior and authored data.
- The editor currently displays a Panda3D offscreen framebuffer through Qt image readback. V3 must measure frame time and responsiveness before changing that path. Play uses a separate runtime snapshot.
- Authored screens and gameplay data are project-owned. Scene transitions keep one native game window and clean up outgoing scripts, audio, physics and nodes. Narrative state and player preferences persist separately under their versioned formats.
- Reusable prefab packages carry stable dependency references, remapped instance IDs, file digests and provenance. Windows audio currently uses system XAudio2; platform-specific audio changes require an adapter and payload review.
- Model import uses panda3d-gltf. Stage 26 adds an opt-in PBR path with glTF materials and exposure; V2 projects and material overrides retain the legacy renderer by default.
- Stage 27 PBR lighting uses optional directional shadow maps per project (off/512/1024 px), direct point lights without point shadows, authored ambient and directional lights for static fill, and a scene-wide static reflection probe. The probe is a uniform filtered cubemap built from an authored color and strength; it is a low-cost fallback, not a captured room reflection. Authored Atmosphere enables PBR shader fog only when density is positive. Legacy projects retain their original renderer and light behavior.
- Stage 28 derives glTF/GLB model and project budget reports without changing imported assets. `LodModels` references lower-detail model assets with distance switches; `StaticCollision` is a unit-scale static Bullet box proxy. Project and prefab validation include all LOD references. Report inspection runs on a worker; the existing model import path retains its synchronous behavior.
- The existing script agent uses local Ollama and `qwen2.5-coder:1.5b` for structured Python proposals. An asset agent may use a different locally installed model after capability, hardware, model-license and commercial-use review. Generated code is never automatically executed.
- Windows x64 is the verified primary target. Linux and clean-machine behavior require platform-specific evidence. Performance claims require measurements on named hardware and scene fixtures.
- Standalone exports exclude the editor and AI. Preserve asset provenance, approved source digests, payload inventory, SBOM, notices and credits. Exact redistribution obligations are tracked in `THIRD_PARTY.md` and `LICENSE_POLICY.md`.

Historical design rationale and stage-specific decisions are preserved under `docs/archive/v1-v2/` and in Git. Read those records only when a change touches the relevant contract.
