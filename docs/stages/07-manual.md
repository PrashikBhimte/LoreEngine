# Stage 07 manual acceptance — Local AI agent

Use a scratch project for this test. Live proposal generation requires a running local Ollama service.

## Setup

Use the existing Windows CPython 3.13 virtual environment. If Ollama is missing, install its Windows app in your user account. Open a fresh PowerShell window after installing and start Ollama from the Start menu if its service is stopped. [Official Windows installer](https://ollama.com/download/windows)

```powershell
ollama list
$trial = Join-Path $PWD ('build/stage07-manual-' + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m tools.stage07_fixture $trial
.\.venv\Scripts\python.exe -m loreengine.editor
```

Run these commands from the repository root. If `ollama list` omits `qwen2.5-coder:1.5b`, run `ollama pull qwen2.5-coder:1.5b`. If the CLI cannot reach the service, start Ollama from the Windows Start menu and try again. In the editor, use **Project → Open Project…** and select the project.json printed by the fixture command. Open **View → Local Assistant**. **Generate proposal** connects automatically to Ollama at `127.0.0.1:11434` and requests the installed model. Generation may take a while on CPU. [Model details](https://ollama.com/library/qwen2.5-coder:1.5b)

| Check | Procedure and expected result |
| --- | --- |
| M07-01 | Open **Local Assistant**. While the status says **Loading**, the prompt and **Generate proposal** are disabled, and you can still resize the editor or select objects. Wait for **ready**. Select **Exit door** in Hierarchy, enter “Require the brass key before opening the exit door. Show Locked if the key is missing.”, then click **Generate proposal**. Expect a proposal identifying the door. If warm-up fails, check `ollama list` and use **Retry model load**. |
| M07-02 | Read the attachment ID and full diff. Look for class Script(Behaviour), on_interact, context.has_item("brass"), context.open_door() in the successful branch, and a message in the locked branch. The source path should be within scripts/. |
| M07-03 | If the diff is suitable, click **Apply reviewed diff**. Expect an applied status and a script path under Inspector → Behaviour for Exit door. Choose **Project → Save Project**. |
| M07-04 | Choose **Play → Play First-person Room**. Expand **Show Details** in the review dialog and approve the source only after reviewing it. Walk to EXIT and press **E**. Expect it to stay closed and display the script’s locked message. Get the key from the left pedestal, return and press **E**. Expect the door to open and you to be able to cross the exit. Close the room window. |
| M07-05 | In the editor choose **Edit → Undo**. Expect the door attachment and the newly created file to disappear. Choose **Edit → Redo** and save before the offline test. |
| M07-06 | With Ollama running, generate another proposal and resize or switch editor panels while it waits. Click **Cancel request** and wait for the result to be discarded. Quit Ollama from the Windows tray. Use **Play → Play First-person Room** and verify the approved key and door script still works. |

Record actual results by ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).

For the timeout retest, use `ollama ps` after the dock reports **ready** to check that the model is loaded. Leave the dock open for more than two minutes and check again. After closing the dock, LoreEngine stops renewing the model. The last request leaves up to two minutes of residency, and other Ollama clients can also keep the model loaded. Warm-up and generation each have a five-minute response timeout.
