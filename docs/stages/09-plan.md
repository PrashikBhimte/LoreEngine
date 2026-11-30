# Stage 09 implementation plan

Target Windows x64 using the approved Stage 06 narrative room as a scratch export fixture. The export should launch the selected startup scene at the configured resolution from a standalone folder and remain playable without Python, Qt, the editor, Ollama or internet access.

1. Inspect the Stage 00 freezer configuration and deployed DLLs. Build and test a GLSL-only Panda3D candidate that excludes Cg. Record the origin and exact versions of the wheel, build tools and bundled native files. Verify transitive DLL imports and real graphics startup before selecting the packaging baseline.
2. Build a project preflight that resolves startup scene, story graph, referenced assets and bound scripts using existing project path validation. Report missing inputs before packaging. Carry forward exact-source approval for Python scripts. Produce logs with actionable errors.
3. Add the editor Export UI and use the same build path for automated smoke tests. Expose startup scene, resolution and output folder. Run the build outside the Qt thread and stage outputs before publishing them to the chosen folder.
4. Inventory the final files by version, origin, license and hash. Generate notices and an SBOM for the actual payload. Fail the commercial export gate on unresolved redistribution terms, unexpected native files, or mismatched hashes. Verify Microsoft runtime provenance alongside Panda3D and the Python runtime.
5. Exercise the relocated build, native scene startup and both story endings offline. Record the exact candidate and release evidence for the user's clean Windows check.

| Automated check | Acceptance evidence |
| --- | --- |
| A09-01 | Export the scratch project and launch it from an unrelated directory with Python removed from PATH. Verify startup scene, resolution and logs. |
| A09-02 | Check the shipped inventory and transitive native imports. Verify Qt, editor, Ollama and model weights are absent and the Cg-free candidate has no Cg imports or DLLs. |
| A09-03 | Reject missing assets, invalid startup settings, and unreviewed or modified script sources. Verify failed builds preserve any previous output. |
| A09-04 | Launch and exercise gameplay without Ollama or internet. Verify the runtime uses only the staged project. |
| A09-05 | Verify notices and SBOM match the candidate. Reject unknown or unapproved redistributables and changed payload files. |

Manual acceptance requires M09-01 through M09-04 on the [manual guide](09-manual.md). In particular, a restricted PATH smoke test is evidence for relocation. The clean-target check uses a Windows machine or VM without Python installed.

The user owns the clean-target VM and will perform M09-03 during manual acceptance. Automated checks use the development environment.

Compare the Cg-free rendering candidate with the existing baseline. The [Cg audit](09-cg-audit.md) verifies the Stage 00 binaries and identifies the official redistribution grant. A candidate that retains Cg must preserve the verified files and satisfy the license obligations. The commercial export gate requires cleared provenance and terms for the complete candidate, including any Microsoft runtime files.
