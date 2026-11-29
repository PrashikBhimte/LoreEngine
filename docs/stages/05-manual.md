# Stage 05 manual acceptance — First-person gameplay

**Ready for manual testing on Windows.** Use the standalone first-person room.

## Setup

Use the existing Windows x64 CPython 3.13 virtual environment. From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m loreengine.gameplay
```

Expect **LoreEngine | Stage 05 First-person Room**. Click the window if needed to focus it. At spawn, the exit is straight ahead, the brass key is on the left pedestal, and the maintenance note is on the right pedestal. The light switch is to the right of the exit. The [procedural room](../../loreengine/gameplay/room.py) and its original WAV cues are generated at launch.

| Check | Procedure and expected result |
| --- | --- |
| M05-01 | Move the mouse and walk with **WASD**. Check that turning affects your walking direction and that releasing the keys stops movement. |
| M05-02 | Hold forward against a side wall, then against the door marked **EXIT**. Expect both to block passage. Aim at the door and press **E** before collecting the key. Expect a message that it needs the brass key. This also covers the locked part of M05-04. |
| M05-03 | Return to the left pedestal, aim at the brass key and press **E** when prompted. Expect the key to disappear, the HUD to show it, and a short high tone to play. Report whether you heard the tone. |
| M05-04 | Return to the exit with the key and press **E** while aiming at the door. Expect a lower tone and the door to clear the opening. Walk through it and look for **Exit reached**. |
| M05-05 | Aim at the note and press **E**. Expect readable text and suspended movement. Press **Escape** to close the note and return to the room. |
| M05-06 | Aim at a nearby wall and press **F** twice. Expect a beam on the wall and then the original lighting. Approach the turquoise switch by the exit and press **E** close to it. Expect a switch tone and the room lighting to change. Repeat to restore the light. |
| M05-07 | Press **Escape** during play. Expect a pause panel, visible pointer and stopped movement. Press **Escape** again and check mouse look and movement resume. **Alt+Tab** away and back to check that focus loss leaves the game paused. Press **Q** from Pause to exit cleanly. |

Record your results by test ID in [MANUAL_TESTS.md](../../MANUAL_TESTS.md).

## Close-up visual retest

Relaunch and walk into a side wall, then into the closed exit door, until each stops you. Look straight at the surface from that position and turn slightly left and right. Expect each surface to stay visible and opaque as you stand against it.
