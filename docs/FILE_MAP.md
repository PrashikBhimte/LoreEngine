# LoreEngine file map

Use this as a starting point, then inspect the linked code and its callers before editing. Update entries when ownership changes. `rg` remains the source of truth for references.

| Feature | Main files | Focused checks |
| --- | --- | --- |
| Project manifest, assets and settings | `loreengine/assets/project.py`, `settings.py`, `codec.py`, `paths.py` | `tests/integration/test_editor.py`, `test_stage24.py` |
| Screen documents and validation | `loreengine/assets/presentation.py`, `screen_layout.py`, `screen_routes.py`, `story_screens.py` | `tests/integration/test_stage19.py` through `test_stage24.py` |
| Screen editor and migration | `loreengine/editor/presentation.py`, `screen_layout.py` | `tests/integration/test_stage24.py` |
| Native menus and HUD | `loreengine/gameplay/menu.py`, `widgets.py`, `story_menus.py`, `window.py`, `story_mode.py`, `story_overlay.py` | `tests/integration/test_stage21.py` through `test_stage24.py` |
| Scene loading and game lifecycle | `loreengine/gameplay/loading.py`, `scenes.py`, `session.py`, `room.py` | `tests/integration/test_gameplay.py`, `test_stage23.py` |
| Narrative graph and saves | `loreengine/narrative/story.py`, `storage.py`, `cinematic.py` | `tests/integration/test_gameplay.py`, `test_stage24.py` |
| Public Python behavior SDK and script approval | `loreengine/sdk/api.py`, `source.py`, `loreengine/runtime/scripts.py`, `backend.py`, `loreengine/editor/script_panel.py` | `tests/integration/test_sdk_runtime.py`, `test_stage23.py` |
| Editor project and scene workflow | `loreengine/editor/window.py`, `document.py`, `projects.py`, `scene_tools.py`, `viewport.py` | `tests/integration/test_editor.py` |
| Export and launch | `loreengine/exporter/build.py`, `launch.py`, `inventory.py` | `tests/integration/test_export.py`, `test_stage24.py` |
| Integrated V2 demo and release evidence | `tools/stage18_fixture.py`, `loreengine/exporter/inventory.py`, `docs/stages/18-manual.md` | `tests/integration/test_stage18.py` |

Stage plans and acceptance guides are in `docs/stages/NN.md` and `NN-manual.md`. `ROADMAP.md`, `TRACKING.md`, `PROGRESS.md`, `progress.json`, and `MANUAL_TESTS.md` carry scope and gate evidence.
