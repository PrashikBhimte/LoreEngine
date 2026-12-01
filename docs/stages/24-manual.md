# Stage 24 manual guide — Game UI migration and export parity

Planned. The checks depend on Stage 24 implementation.

## Setup

Windows x64, the LoreEngine virtual environment and a fresh scratch project. From the repository root use `./.venv/Scripts/python.exe -m tools.stage10_demo build/stage24-manual` and `./.venv/Scripts/python.exe -m loreengine.editor`. Open the printed project manifest. For an export use the [Windows prerequisites](09-manual.md#setup) and a fresh export destination.

## M24-01

Upgrade an existing project, reopen its saves and preferences, and compare customized UI and Python actions in preview and a relocated EXE. Record the observed result in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).
