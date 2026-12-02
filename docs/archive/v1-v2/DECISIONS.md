# Architecture decisions

## Stage 09 Windows standalone export

The editor invokes the exporter in a separate Python process. The exporter freezes a runtime entry point into a Windows GUI executable with Panda3D's deploy wheel. It stages a saved project snapshot, its asset sidecars, and the exact source bytes approved in the editor. Room interaction cues are generated at build time. Runtime paths derive from the executable location and player logs and story saves use a project-specific directory under LocalAppData. The builder publishes by renaming a complete candidate into a new output folder.

The stock Panda3D candidate contains both hash-verified NVIDIA Cg files. The exporter inventories PE imports and native hashes, bundles available notices, and labels builds as test candidates. Commercial review is a separate verification of the complete payload against named review evidence. The release review profile takes Microsoft VC runtime DLLs from the host and links to Microsoft's installer. The Cg-free experimental candidate launched, but its render probe produced an OpenGL error. The pinned stock renderer remains the baseline.

## 2026-11-30 — Stage 07 local model warm-up

Opening Local Assistant asynchronously preloads the configured model with the same context size used for proposals. Proposal controls enable after Ollama acknowledges readiness. The editor renews a two-minute keep-alive approximately every 45 seconds while the dock stays open. Proposal requests also renew it. Closing the dock stops renewal and lets the shared Ollama service manage model eviction. A failed load leaves the controls disabled and offers an explicit retry.

## 2026-11-29 — Stage 08 authoring

The editor keeps the project story in a version 1 story.json alongside the scene manifest. Story and scene changes share Qt undo history. Explicit Project Save atomically replaces each changed data file. Automatic recovery continues to cover scene data. A syntactically readable story draft can be saved with invalid references so an author can return to it. The existing runtime validator controls Play eligibility.

Story Play uses the native gameplay process with the Stage 04 source approval gate. The child emits size- and rate-limited read-only story snapshots on stdout. Qt drains that stream as events arrive and leaves pipe diagnostics in the console. A story action is declarative data with camera poses and timed cues. The runtime presents it on node entry, pauses it with the game, then restores the player camera before control resumes. Loading a save on a cinematic node starts that shot from the beginning. Preview uses a temporary camera pose in the existing render surface and restores the authoring orbit.

Atmosphere is an optional scene component applied when the native scene loads. Older scenes keep their existing rendering defaults. The editor measures Panda3D render, readback and Qt image preparation time over recent frames. The reported rate measures actual editor viewport updates, including the effect of idle time.

## 2026-11-29 — Stage 07 local proposals

The editor sends bounded context and a structured request to Ollama on the IPv4 loopback address. A worker handles I/O and returns text to Qt. Cancellation discards late results. Project changes happen on the editor thread after checking exact selection, scene, asset registry and source state against the reviewed proposal.

The editor chooses the script destination and validates the response's entity ID, destination and Python structure. One Qt undo command applies the source and attachment, restores the file if scene application raises, and detects external source edits before undo or redo. File replacement is atomic. The project manifest follows the existing explicit Save workflow. Stage 04's exact-source Play review still applies, and the separate room process verifies source hashes before starting. The Python checks constrain proposals and trusted scripts still run with user permissions.

Ollama uses the selected Qwen Coder model installed separately from LoreEngine. The first provider uses Ollama directly. The optional llama.cpp adapter remains a future alternative. Runtime room play has no provider dependency.

## 2026-11-29 — Stage 06 narrative runtime

The story graph uses versioned declarative JSON and stable IDs. Validation checks references and graph reachability. Choices use an explicit flag condition and stable ID order. The narrative session consumes ordered native gameplay events and advances timed actions using elapsed Bullet ticks.

The room and Dispatch use distinct runtime scenes. Scene transitions recreate native resources and carry the relevant room state forward. Explicit saves and chapter checkpoints are atomic files in one slot, each tied to the graph revision. Saved state contains the active node, from which the chapter and objective are derived, plus flags, completed objectives, remaining timer and player state. The standalone launcher supports the original room and an opt-in story mode.

## 2026-11-29 — Stage 05 first-person room

The standalone room uses the runtime frame driver, a native Bullet capsule, and the existing fixed-step world. A ray mask excludes the player and exit trigger so the first solid surface governs interaction and occlusion. Door and pickup changes update native colliders. Gameplay events are session-local.

Panda3D owns the HUD and mouse capture. Pause and the note overlay suspend simulation, clear held movement and release the pointer. Subdivided room faces give the native spotlight enough vertices to show a localized beam. Interaction cues are generated PCM WAV assets and use the same Windows playback implementation as the Python SDK.

## 2026-11-29 — Stage 04 script execution boundary

Script bindings store a relative `scripts/` path and scalar overrides. The editor derives property metadata from the AST and compiles a source snapshot without importing the script. Play approval is scoped to the project, script path and SHA-256 of the exact source bytes in the current editor session. Reopening a project reads data only. Approved Python runs with the user's permissions.

Each isolated runtime owns its behaviour instances, modules, events and timers. Events and timers dispatch at fixed simulation boundaries, and Bullet supplies rigid contact and ghost overlap transitions. Stop releases subscriptions, timers and modules before destroying the native scene. Script callbacks run on the runtime thread and should remain short.

## 2026-11-29 — Stage 03 project storage

The project owns one versioned `project.json` manifest with a scene UUID, entity UUIDs, typed components and an asset registry. Asset IDs refer to project-relative files under `assets/<id>/`. Imports copy validated local resources into independent bundles. The pinned glTF converter supports direct local BIN buffers and PNG/JPEG images, and the importer rejects external URLs and encoded resource paths. Provenance is recorded as supplied by the author.

The last successfully opened project folder is stored in local editor preferences. Startup opens it through the same project and recovery flow as the Open Project command. A moved or inaccessible folder leaves the default scene available and reports the failed path in Console. The project manifest remains portable.

Save writes and flushes a sibling temporary file before replacing the manifest. Autosave writes a separate recovery manifest every 15 seconds while the project is dirty. Recovery opens only on request and checks the saved scene ID. Prefabs capture an entity subtree and allocate new entity IDs on placement. Per-instance tint and texture are editor commands. WAV playback is a Windows asset-browser preview. Asset decode and scene reload run on the editor thread, and large-file responsiveness remains unmeasured.

## 2026-11-29 — Stage 02 editor preview and play

Qt owns focus, dock layout and painting. The editor uses an 800 × 600 Panda3D offscreen buffer through the runtime backend. It requests a new readback on edits and camera motion and targets about 30 render updates per second during play. Qt scales the latest frame on resize. Picking uses Panda3D collision bounds, and Qt draws projected axis handles over the rendered view. The readback cost and large-scene editing performance remain unmeasured.

The authoring document owns selection and the undo stack. Play creates its own native scene and Bullet world from authoring data. Box scale is baked into collision dimensions and applied to a visual child, so play accepts transformed rigid boxes without changing authoring transforms or the runtime's rigid-root contract. Pause suspends advancement and Stop rebuilds the authoring view.

## 2026-11-29 — Stage 01 runtime ownership

The Panda3D backend instantiates a snapshot of the scene registry, parents native nodes by entity ID, and owns their lifecycle. Bullet updates the instantiated poses at 120 Hz. The runtime clamps catch-up to 100 ms per frame to bound work after a stall. Panda3D's event loop dispatches physical press and release events into held actions and clears them on loss of window focus. The initial backend supports one active camera, procedural box meshes and box colliders on root entities with unit scale. Stage 01 uses the existing pinned Panda3D dependency.
## 2026-11-29 — Stage 00 candidate contracts

These contracts are proposed for stage approval. The probe under `spikes/stage00` is disposable.

| Module | Boundary |
| --- | --- |
| runtime | Owns native scene, render and physics lifecycle. Accepts validated scene data and input actions. Exposes events and snapshots. |
| sdk | Exposes stable entity IDs, transforms, action events and commands through backend-independent Python interfaces. |
| gameplay | Implements player actions and interactions using the SDK. |
| narrative | Evaluates ordered events against a versioned graph and serializes flags, objective state and current graph position. |
| editor | Owns command history and editable scene. Play uses a separate runtime snapshot. Qt owns the editor event loop and schedules bounded engine steps. |
| assets | Resolves project-relative asset paths and reports import errors with asset IDs. |
| intelligence | Produces structured proposals through an optional local provider. Apply via reviewed editor commands with undo. |
| exporter | Stages runtime, assets, reviewed game scripts, and notices. Editor and AI dependencies stay outside the export. |

### Scene v1 proposal

Root fields are `schema_version: 1`, `scene_id`, `entities`, and optional `metadata`. Each entity has a unique stable UUID, name, optional parent UUID, and local transform with position in meters, quaternion in XYZW order, and scale. Basis is right-handed, Z up, +Y forward. Components use string type keys and typed JSON payloads. Asset records resolve forward-slash paths relative to the project root. Validate finite transforms, duplicate IDs, missing references, parent cycles, unsupported versions and paths that resolve outside the project before instantiation. Preserve authoring metadata across supported-version round trips. Use explicit migrations and validate before replacing the on-disk scene.

### SDK lifecycle

Validate and instantiate the scene, create script instances, call `on_start(context)`, dispatch ordered `on_event(event)` callbacks during the simulation, then call `on_stop()` and release subscriptions during teardown. Native code owns physics and rendering. Deliver script errors with entity ID and traceback. Scripts are trusted Python. Review AI proposals before any authorized script execution.

### Platform and risks

Windows x64 and CPython 3.13 are the initial evaluation target. Linux remains an unverified target. Test native parenting, DPI, input routing and window teardown on interactive Windows. If native embedding fails, compare a separate viewport window and Dear ImGui before selecting an editor path. If frozen builds cannot carry reviewed scripts reliably, evaluate an explicit build-time script manifest or a relocatable runtime distribution. Verify real GLB geometry and material conversion before adopting the importer for production. Measure frame timing and editor responsiveness on integrated graphics before making performance claims. Exact binary provenance, native dependency notices and LGPL distribution obligations remain release blockers until resolved. See the stage evidence log for actual test results.

The stock Windows wheel passed the native, Qt and frozen launch checks. Keep it as a feasibility artifact. The proposed commercial path is to evaluate a source-built Panda3D wheel with Cg disabled, retain GLSL, regenerate the native inventory, and rerun the deployment checks. This requires a reproducible Windows native build and clean-machine verification. [Panda3D build options](https://github.com/panda3d/panda3d/blob/master/doc/INSTALL)

### Qt viewport presentation follow-up

The native Win32 child passed scripted framebuffer checks but failed live resizing on the user's Windows desktop. The parent clipping workaround produced repeated paint fragments. The revised probe gives Qt sole ownership of widget composition and input. Panda3D renders the same scene in an offscreen buffer and sends a frame to Qt at startup and after rotation. The fixed 640 × 480 buffer scales proportionally on resize. The user confirmed the revised probe passed M00-02 on Windows. A production viewport would need dynamic sizing and measured readback latency or a shared GPU surface before adopting this path for continuous play.

## Stage 11 — Editor presentation

Use Qt Fusion and a LoreEngine palette for portable editor chrome. Qt actions retain their text, shortcuts, and state while the toolbar uses high-DPI pictograms. Appearance preferences live in the editor's existing per-user QSettings store under `appearance/`. Project files and runtime interfaces have no dependency on these preferences.

The dark palette uses near-black and charcoal surfaces with neutral gray selection backgrounds. The mint accent is reserved for branding and links.

The original hexagonal L mark has an SVG source and a multi-resolution ICO used by Qt and the Windows Explorer shortcut. The shortcut launches the source editor through the local virtual environment. The Version 2 local Windows editor package uses a versioned .NET launcher and isolated CPython runtime from the Version 1 packaging workflow. Its source and local payload remain separate from any redistribution decision; the package needs its own license review before distribution. The Help menu displays the repository's existing third-party notices, licensing policy, and bundled license files. The repository currently contains no top-level LoreEngine license grant.

## Stage 12 — Project identity and export naming

Project manifest v2 adds a Windows-safe display name and a stable project UUID. The nested scene format keeps its own schema and ID. Legacy manifests derive their project UUID from the scene ID so their existing standalone player-data location remains valid. Their source folder provides the suggested name. Rename atomically updates saved metadata and preserves the manifest timestamp so pending recovery stays available. A recovered project takes its name and ID from the saved manifest.

The editor stores its local catalog in per-user QSettings. Name comparisons use Unicode normalization and case folding. A short cross-process lock serializes catalog edits and editor saves. The catalog retains names for missing paths, allowing moved projects to reopen under the same ID. A second source copy with an intact original and the same ID is rejected.

The editor passes a destination parent and the build process derives the final folder from the saved project name. Direct exporter calls can still pass a final folder. Panda3D freezes a fixed internal app target, then the builder names the executable before inventory and publication to the output directory. Existing output folders are rejected. Build logs distinguish retry attempts. The staged manifest carries the workflow's project UUID and title into the standalone runtime. No dependency or license inventory changes were introduced by the naming feature.

The optional icon is a per-export input. The builder validates a bounded PNG, writes it to temporary build storage, and passes it to the existing Panda3D Windows resource builder. The final executable hash covers the embedded icon. An export with an empty icon field uses the existing freezer options.

## Stage 13 — Hierarchy and reusable prefab packages

The existing scene parent ID is the hierarchy relation. Empty groups are ordinary transform-only entities, so existing scene documents and prefab files retain their format. Reparenting computes the equivalent local transform with Panda3D and records the change in the editor undo stack. A zero-scale target or a move requiring shear is rejected because the scene stores translation, quaternion and scale. Bullet entities can live below transform groups. The physics backend requires unit local scale and rejects a rigid body below another rigid body. Editor Play keeps its existing local-scale baking path.

Prefab instances allocate fresh entity IDs and remap parent links while retaining descendant local transforms. Model and material references keep their IDs for in-project placement. Package import maps them to fresh IDs and keeps their provenance. The versioned package is a portable directory containing a manifest, the prefab scene, and its referenced files with SHA-256 digests. The editor runs copy and validation on a Qt worker and updates its asset registry after publication. Model sidecar resources retain their paths relative to their model.

Reusable redistribution requires an explicit provenance flag per dependency. Existing assets can be updated in the editor after their terms are checked. Packages can include directly attached Python sources with a provenance record. Those scripts are inspected and compiled for syntax during validation, and the existing per-source review is required before execution. Fixed UUID references in attached Python are reported because the engine cannot remap arbitrary source code. Authors remain responsible for external lookups and any additional Python modules their scripts use.

## Stage 14 — Project settings and Windows audio

Project manifest v2 accepts an optional settings object for release metadata and Windows startup display defaults. Older manifests receive the default object on open. Normal saves and autosaves persist settings with the scene. The editor's cross-process save lock serializes manifest writes, and a scene-only save copies newer saved settings from disk. The export stages the same metadata, with an optional windowed resolution override in its launch configuration.

Use a borderless native window at the primary desktop resolution for fullscreen startup. Exclusive mode was rejected by the Windows display driver during verification. The borderless window preserves the current desktop mode and refresh rate. Embedded editor Play retains its offscreen dimensions.

Use Windows system XAudio2 2.9 for runtime WAV playback. The mixer owns one buffered native voice each for music and effects and applies master gain on the output voice. Calls stay on the runtime thread, with mixing and looping performed by XAudio2. Teardown destroys source voices before the master voice and releases the native engine. The standalone inventory records the dynamically loaded system component. [Dependency inventory](../../THIRD_PARTY.md)

Editor Pause stops the active XAudio2 voices while preserving their buffers and sample cursors. Resume restarts those voices alongside the simulation timer. The same Project Settings dialog handles initial creation and edits. Creation writes the initial metadata on the first manifest save. Renaming uses the Stage 12 catalog and updates the saved name immediately. [XAudio2 voice stop](https://learn.microsoft.com/en-us/windows/win32/api/xaudio2/nf-xaudio2-ixaudio2sourcevoice-stop)

## Stage 15 — Authored scene catalog and single-window loading

Project manifest v3 adds a startup UUID and a named catalog of scenes. Each scene uses the existing scene codec. The original scene and project UUIDs stay in place, and single-scene projects can still use manifest v2. The editor saves scene data and catalog changes together and checks the saved scene revision before writing over it. Scene switching requires a clean editor and starts a fresh undo history for the selected scene. Legacy Last Room graphs retain `room` and `dispatch` aliases. Their Dispatch scene gets a UUID derived from the project UUID and becomes persistent authored content on save. Leaving the graph document unchanged preserves its save revision.

Project Scene export opens the selected startup scene. For Play Story and Project Story export, the start node's chapter must resolve to that same scene. Each chapter destination can be reassigned through Story Tools.

Editor story preview and standalone use one ShowBase, native window and frame driver. The worker reads the saved project, validates the requested scene and dependencies, and compiles reviewed source snapshots. Native entity creation stays on the engine thread, with a limit of eight entities and a four-millisecond target per frame. A single native importer call can exceed that target. The loading view shows the current phase and actual completed entity count. Setup, activation and I/O failures offer retry with fresh disk reads or quit in the same window.

The loader releases outgoing script sessions, audio voices, physics objects and scene nodes at the transition boundary. Chapter entry uses the authored camera pose for spawn and carries inventory, door and flashlight state. F5 saves and F8 checkpoints retain the story format and use the same loading path. Chapter checkpoints are written after activation. Cross-scene script bindings use the existing approved source digest workflow in preview and export. The runtime uses the Panda3D and XAudio2 components already listed in the dependency inventory.

Windows export publication retains the final directory rename after inventory. An open file in the staging directory can block that rename, so the export child process retries the Windows access and sharing errors for a bounded period. It logs retry attempts and preserves a destination created during the build. Cleanup is best-effort if a file remains locked after a failed build.

## Stage 16 — Story presentation and save slots

An optional version 1 `presentation.json` stores the opening, menu, loading screen, notice references and autosave policy. Older projects open at the default main menu with autosave off. The editor writes changed presentation data atomically through Save Project. Artwork points to existing texture UUIDs and keeps the asset's provenance. Authored notices stay under the project's `notices/` directory. Project Story exports stage those files, the engine notices and the asset credits, and include them in the payload inventory.

Project Story preview and exports share native Panda3D screens in the gameplay window. Loading validates the graph and presentation off the frame thread. The loader retains the existing native scene activation and teardown path. Pause suspends simulation and the existing XAudio2 voices. Keyboard focus and pointer visibility follow the current screen. Windows opens local notices through its file associations.

Numbered slots use `manual-1.json` through `manual-3.json`. The automatic slots use `autosave.json` and `checkpoint.json`. Quick Save retains `story.json`. Every file uses the existing version 1 snapshot and graph revision. Slot metadata comes from the validated save and the modification time of that same open file. Chapter-entry saves run after destination activation. A story that changes chapters within one scene records the entry at the chapter boundary. Loading a slot restores its saved state without writing a fresh chapter entry.

## Stage 17 — Player preferences

Project Settings authors the Project Story display cap and gameplay defaults. The default cap for older projects is 3840 × 2160. The Stage 14 startup fields remain the fallback window size for story games and retain their startup meaning for direct launch modes. Player preferences use a separate atomic, versioned JSON file inside the existing preview or standalone data directory. Display changes use the existing Panda3D window, with a 12-second confirmation period and a fallback on startup failure. Gameplay bindings use letters or mouse buttons. Escape, menu navigation, and story save shortcuts remain reserved.

## Stage 19 — Authored game screen layouts

The opening and main menu can store a widget list in the existing versioned project presentation. Each widget has a UUID, proportional canvas geometry, appearance, and an optional action from the runtime's action registry. List order defines layering and keyboard traversal. Legacy presentations retain their existing layout until an author creates a template. Qt edits the layout and the native Panda3D runtime renders the same saved document in Play Story and the export. The Game Presentation canvas is a placement preview. Play Story shows the final font, art, wrapping, focus, and action behavior.

Fonts are imported project assets with the same provenance flow as textures. The exporter carries referenced font assets with the existing registry and inventory. Existing projects and direct launch modes retain their original behavior. Stage 20 extends the layout model with responsive containers and more widget types.

## Stage 20 — Responsive layout and native widgets

The shared layout pass computes nested frames, container padding, row and column flow, and horizontal anchors. Named styles reuse text size and colors. Authors can opt into the full responsive canvas per screen. Ordered fallback fonts choose the first face covering a label. Widget state is screen-local, and channels share values between compatible controls. Aspect changes rebuild native widgets while retaining their values and focus. Scroll widgets clip authored text or repeated list rows. Stage 21 will supply live settings and save data to the same widgets.

## Stage 21 — Authored game routes and live bindings

Optional named layouts in `presentation.json` replace individual runtime screens. Each route declares its allowed actions, mandatory recovery controls, and typed channels. Save and notice screens consume real rows with callbacks into their existing services. Loading progress is reported from the scene builder, and confirmed display changes retain the native rollback timer. The initial bootstrap uses the built-in loading view while it reads the project UI. Settings apply live and coalesce preference writes. Numbered slot policy controls which slots can be written through the menu. Previously populated slots remain loadable after reducing the authored count.
