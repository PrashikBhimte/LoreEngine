# LoreEngine roadmap

`ROADMAP.md` is the development status source of truth. Statuses: **Pending**, **In progress**, **Awaiting manual approval**, **Blocked**, **Completed**. One approved feature or stage may be in progress at a time. Record concise test evidence here while a stage is active; detailed changes belong in Git and completed features in `CHANGELOG.md`.

## Product direction

Build an offline-capable, Python-scriptable, professional but lightweight 3D engine for realistic first-person narrative, horror, mystery, escape-room and cinematic games. Author scenes, lighting, story and UI visually; export standalone commercial games without the editor, AI or internet. Preserve V2 projects and public APIs. Favor modest integrated graphics and 16 GB RAM, but claim performance only after measurement. Windows is primary; Linux support requires testing. Steam is the first distribution target, Epic a possible later target subject to current rules. Multiplayer and open-world streaming are outside the current scope.

## Current status and carryover

- **Current task:** Stage 27 realistic interior lighting was approved; Stage 28 production asset pipeline is authorized next. The V2 editor package follow-up is deferred at the user's request.
- **V1 Stages 00–10:** Completed, version 1.0.0 on `v1`.
- **V2 Stages 11–24:** Completed, version 2.0.0 on `main` and `v2`; `v3` starts at that checkpoint. Stage 18 demo manual checks and publisher sign-off were reported by the user. Historical approvals and evidence are preserved under `docs/archive/v1-v2/` and in Git.
- **V2 editor package follow-up:** Manual checks M24-R1–R4 for the exact `build/LoreEngine-2.0.0-Windows-x64` package remain **unreported**. Its relocated/clean-machine run and exact payload redistribution review remain pending. See [preserved manual guide](docs/verification/v2-editor-package-manual.md). Do not infer that the game export sign-off covers this editor package.
- Preserve existing automated tests, project/save compatibility, standalone export, dependency inventory and release obligations. Review `THIRD_PARTY.md` and `LICENSE_POLICY.md` for commercial release.
- **Other production backlog:** Accessibility, input remapping, crash diagnostics, platform adapters and save compatibility remain product requirements. Prioritize them alongside later V3 stages or before release as evidence warrants. No Linux, broad performance or clean-machine claim is implied by the V2 Windows checks.

## V3 planned stages

Stages 25–31 are planned and will be implemented one at a time after explicit authorization. The detailed design and measurable targets are decided during each stage. Status alone does not authorize implementation.

| Stage | Status | Intended outcome and acceptance focus |
| --- | --- | --- |
| **25 — Performance baseline** | Completed | Representative first-person scene fixtures and repeatable CPU/GPU frame-time, memory, draw-call, load-time and editor responsiveness measurements. Established provisional low-end and discrete-GPU hardware targets and quality tiers. User approved the documented GPU/draw-call reporting limitation. |
| **26 — Rendering foundation** | Completed | Physically based materials, texture maps and color spaces, tone mapping and exposure, with V2 material compatibility and editor/play/export visual parity. Reference materials verified across all three paths. |
| **27 — Realistic interior lighting** | Completed | Measured shadow controls, static reflection fallback, authored ambient/key lighting and restrained atmospheric effects. The user confirmed visible shadows and approved the stage; high tier still needs discrete-GPU evidence. |
| **28 — Production asset pipeline** | Pending | Import diagnostics for scale, materials and dependencies; appropriate LODs, texture profiles, collision proxies and asset budgets. Verify a complex GLB and measure size, memory and load time. |
| **29 — Scene performance** | Pending | Target proven bottlenecks with visibility/culling, repeated-prop instancing and bounded background preparation. Verify dense rooms and scene transitions without editor stalls. |
| **30 — Local asset creation assistant** | Pending | Prompt-to-reviewable prop package with geometry, realistic materials/textures, collision, LODs, provenance and author-approved import. Reuse the script agent's bounded proposal/review pattern. Evaluate a separately installed model if the current coding model is unsuitable; check capability, hardware, weight license, commercial terms and output quality before adoption. Never automatically execute model-generated Blender/Python code. Verify one useful, editable, efficiently packaged prop. |
| **31 — First-person production tools** | Pending | Prioritize interaction, animation/camera, spatial audio, decals and scene debugging from a polished vertical slice. Verify authoring without engine-specific workarounds. |
| **32 — V3 release candidate** | Pending | Deferred until the user decides V3 feature scope is complete. Run compatibility migration, quality preset, exported profiling, dependency/licensing, relocation and clean-machine gates then. Stage 32 does not close V3 after Stage 31 automatically; additional stages may be inserted first. |

## Development gate

For an authorized stage: inspect affected code; present a concise plan in chat; implement and test; report actual targeted and relevant integration results; give exact numbered manual checks in chat; stop for user feedback. After explicit approval, update this roadmap and `CHANGELOG.md` and create the authorized Git checkpoint. Full regression is required for major architectural or high-risk changes and release milestones. Do not mark manual checks passed without user confirmation.

## Stage 25 verification snapshot — 2026-12-02

`tools.stage25_baseline` measures the real runtime scene build, simulation and render path, and the Qt editor viewport path. It supplies a 25-entity room, a 225-entity dense prop room, and an optional saved-project load. JSON records resolution, warmup/sample counts, CPU model, GPU renderer/driver, RAM, process working set and scene graph counts. No engine module or public contract changed.

On Windows 11, AMD Ryzen 3 3250U, Radeon Vega 3, approximately 14 GiB RAM, 1280×720, 15 warmup and 60 measured frames: room offscreen frame wall p95 **8.861 ms**; dense offscreen **19.007 ms**; dense window **17.182 ms**, simulation p95 **0.234 ms**, working set **138.2 MiB**. Dense Qt viewport at 800×600: render/readback p95 **36.398 ms**, request-to-frame p95 **72.975 ms**, Qt heartbeat lateness p95 **18.266 ms**. A generated V2 demo project opened in **58.007 ms** and its native scene built in **343.463 ms** in one run. Startup/build timings vary with caches and drivers; these are observations, not performance guarantees. The dense fixture uses simple repeated geometry and is not a realistic textured scene.

The Stage 25 integration tests and affected runtime/editor suites exited 0 with **25 passed**; after final benchmark-report changes, the Stage 25 suite exited 0 with **2 passed**. GPU execution time and actual draw calls remain **unmeasured**, explicitly `null` in JSON. Panda3D PStats can capture GPU timing on supported drivers; geometry counts are not draw calls. A graphics profiler is still needed for actual draw-call counts. The separate V2 editor package checks remain pending.

The user reported M25-02 **failed**: the 120-frame editor run timed out. The benchmark had watched the length of a 120-sample viewport deque, which stops increasing when it fills. It now watches the newest sample timestamp. A regression crossing the deque limit and the full 120-frame/30-warmup dense editor command both exited 0; the focused Stage 25 suite exited 0 with **3 passed**. The corrected run reported request-to-frame p95 **131.817 ms**, render/readback p95 **84.674 ms**, and Qt heartbeat lateness p95 **29.588 ms** on this host. These are local observations before the user's successful retest below.

The user subsequently confirmed **M25-01 and M25-02 passed**. Their `build/stage25-manual-window.json` records 120 frames, dense-window frame p95 **14.429 ms** on Radeon Vega 3. Their `build/stage25-manual-editor.json` records 120 frames, request-to-frame p95 **62.268 ms**, render/readback p95 **26.426 ms**, and Qt heartbeat lateness p95 **13.451 ms**. Both reports correctly leave GPU time and actual draw calls `null`; those were not measured by the benchmark. The first PStats launch failed because PowerShell was in `C:\Users\prash` and the relative `.venv` path resolved there.

The user then confirmed **M25-03 passed**: the separate PStats window opened and showed timing graphs. Their `build/stage25-manual-pstats.json` records `pstats_enabled=true` and 1,200 frames; GPU time and draw-call fields remain `null` because PStats is a separate viewer. No numeric GPU time or actual draw-call count was captured. The user explicitly approved Stage 25 with this documented limitation on 2026-12-02 and asked to continue under the V3 workflow. The V2 editor package checks remain deferred.

Provisional V3 quality targets, to revise after representative textured scenes and a second hardware sample: **Low** — Vega 3-class integrated GPU, 1280×720, p95 frame wall at most 33.3 ms, process working set below 2 GiB; **High** — RTX 3060-class discrete GPU, 1920×1080, p95 at most 16.7 ms, process working set below 4 GiB. Editor goal: dense-scene request-to-frame p95 at most 50 ms and Qt heartbeat lateness p95 at most 16 ms. The current dense Qt sample misses both editor goals. These are engineering targets, not verified support claims; the discrete-GPU tier has not been tested.

## Stage 26 verification snapshot — 2026-12-02

Opt-in PBR uses the existing BSD-licensed `panda3d-simplepbr` dependency for glTF metallic/roughness, base color and normal maps, with project exposure settings in editor, play and frozen game. Legacy remains the default for V2 projects. Six Stage 26 tests passed; the affected regression set passed **52** tests. Full regression: **148 passed, 3 skipped, 1 failed**. The failure was `test_catalog_opens_project_and_removal_releases_name`: Windows returned an unspecified error when the test moved a workspace folder to the Recycle Bin in this sandbox. It did not involve rendering. Panda3D glTF texture loading aborted on this host's `#!sandbox` temporary path; reruns with pytest `--basetemp` under `build` passed.

The user confirmed the PBR reference scene changed exposure in the editor and matched in Play mode and the exported game; a V2 game selected Legacy by default. They approved Stage 26 on 2026-12-02. The V2 editor package follow-up remains deferred.

## Stage 27 verification snapshot — 2026-12-02

Added opt-in PBR directional shadow quality (`off`, `low` 512 px, `high` 1024 px); authored static ambient/key lights; scene-wide filtered static reflection color probe; and PBR shader fog for authored Atmosphere components. The editor offers key light and reflection presets. Legacy remains unshadowed. The probe is a uniform room tint, not a geometry capture; point lights remain unshadowed because this SimplePBR version does not support point shadow casters. The reference fixture is a functional material and lighting scene, not a photorealistic content sample. No new dependency or model weight was added.

The Stage 27 suite passed **12** tests, including editor authoring, native pixel difference, scene transitions and frozen game startup. The affected regression set passed **58** tests; three focused editor checks passed after the final preset change. Full regression with the known sandbox Recycle Bin case excluded: **158 passed, 3 skipped, 1 failed**. The older Stage 19 export test hit a transient Windows access-denied rename in the workspace; it passed when rerun alone. The Recycle Bin case was not rerun. No tests were weakened.

On this host's Radeon Vega 3 at 1280×720, the final textured low reference measured **25.122 ms p95**, about **172 MiB** working set, over 240 measured frames. High shadow quality measured **68.590 ms p95** with a 378.742 ms stall in one run, then **24.709 ms p95** over 240 frames in a repeat; this variability prevents a high-tier performance claim. The 800×600 low editor measured request-to-frame **59.072 ms p95** and approximately **212 MiB** working set over 120 frames, missing the provisional 50 ms editor goal. GPU time and actual draw calls remain unmeasured. RTX 3060-class hardware has not been tested. The user reported that manual testing passed, confirmed visible shadows, and explicitly approved Stage 27 on 2026-12-02. High-tier performance and photorealistic content remain separate validation needs.
