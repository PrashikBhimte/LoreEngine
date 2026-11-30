# The Last Room — Demo release notes

The Last Room is an editable Windows x64 LoreEngine demo. Its maintenance room has fog, a switchable light, a note, a physical key and a locked exit. The Dispatch scene offers two endings. Reading the maintenance note unlocks the report option.

## Demo run

1. Open the Stage 10 scratch project in the editor. Show a scene edit and the story graph.
2. Select the exit door. Request key-dependent behavior in Local Assistant and show the full source diff. Only apply reviewed code.
3. Play the story and show the locked message, the key pickup, the door cue and the quiet ending. Explain how the note unlocks the second ending.
4. Export for Windows x64. Show the notices and SBOM, quit the editor, and launch the exported game offline.

Use the [manual guide](10-manual.md) for exact commands, save/load and both endings. In the game, **WASD** moves, the mouse looks, **E** interacts, **F** toggles the flashlight, and **Esc** pauses. **F5** saves, **F9** loads, and **F8** loads the chapter checkpoint.

## Support and release limits

- The review candidate uses Windows x64 and the Microsoft Visual C++ v14 x64 prerequisite. VM graphics depend on the virtual GPU. Use the recorded local profile as development-host evidence.
- The user reviews AI-generated Python before applying or playing. The packaged game runs independently of Ollama and its model.
- Stage 09 publisher sign-off is tied to its exact export. Compare each new payload's inventory and notices and review the current asset and script rights before approving distribution.
- If submitting to Steam, complete its Content Survey against the actual build and player-facing AI-assisted material it contains. For Epic Games Store, review the applicable distribution and content requirements at submission. [Steamworks Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) · [Epic Games Store requirements](https://dev.epicgames.com/docs/epic-games-store/requirements-guidelines/distribution-requirements/requirements-overview)

Stage 10 closes the original demo milestone after acceptance. LoreEngine remains open for more features. Stage 11 and later need their own scope and approval.

## Development-host evidence

The scratch project and the build are in `build/stage10-demo-review`. The candidate SBOM SHA-256 is `ce4d0e70f75dcbaeb4f3e84620958f4cfa58ee6556dd748037e200f7920a79fb`. Recomputing the inventory matched its SBOM. Forty common files matched the Stage 09 candidate byte for byte, including the shipped license files. The generated executable was the only changed native file. Project data changed and WAV asset paths were regenerated for this project.

The 960 × 640 offscreen render and readback profile on the AMD Radeon Vega 3 development host measured 60 frames, with a 9.255 ms median and a 22.702 ms maximum. These results are specific to that host and measurement path.
