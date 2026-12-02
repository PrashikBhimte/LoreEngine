# LoreEngine Editor 2.0.0 for Windows x64

Open **LoreEngineEditor.exe** from the built package. Keep it beside the `app` and `python` directories when moving the package. The editor uses its bundled Python and runs without virtual environment activation.

Requires Windows 10 or 11 x64, .NET Framework 4.x, the Microsoft Visual C++ v14 Redistributable x64, and an OpenGL-capable graphics driver. The optional AI assistant uses a separate Ollama server.

The versioned launcher in a source checkout needs the runtime folder built with `python -m tools.build_v2_editor` from the pinned v2 environment. The package's third-party notices are under `app/licenses` and its file hashes are in `payload.json`.

This build is for local use. Editor redistribution requires the separate review described in the Stage 10 release gate.
