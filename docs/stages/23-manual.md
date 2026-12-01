# Stage 23 manual guide — Python UI SDK and project-owned gameplay

Planned. The checks depend on Stage 23 implementation.

## Setup

Windows x64, the LoreEngine virtual environment and a fresh scratch project. From the repository root use `./.venv/Scripts/python.exe -m tools.stage10_demo build/stage23-manual` and `./.venv/Scripts/python.exe -m loreengine.editor`. Open the printed project manifest. For an export use the [Windows prerequisites](09-manual.md#setup) and a fresh export destination.

## M23-01

Use a reviewed Python behavior to drive a custom screen in a second project and create a distinct interaction and save state without modifying engine code. Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
