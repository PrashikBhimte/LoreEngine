# Stage 05 plan and acceptance matrix

Build a small first-person room with a locked exit and a key. Reuse the Panda3D runtime and Bullet scene primitives so the gameplay demo can run independently of the editor. Keep progress in the running play session.

## Scope and sequence

1. Add a fixed-step Bullet capsule controller with gravity and solid walls. Use WASD for movement and captured mouse input for yaw and pitch. Release the pointer and clear held actions when pausing or losing focus.
2. Cast a short ray from the camera for interactions. Show a prompt for the nearest reachable target. Walls and closed doors should obscure targets. Use **E** to collect a key, read a note, operate the light switch or use the door.
3. Keep key pickups and lock state in a small gameplay model. A key can be collected once. The door stays closed without the matching key. Once unlocked, opening the door clears the passage. Add a trigger beyond the doorway to verify that the player can cross it.
4. Add a flashlight (**F**), crosshair, key and interaction cues, a note panel, and Windows WAV cues for interactions. **Escape** closes the note first when it is open, then toggles Pause on subsequent presses. Pausing suspends movement, physics and gameplay timers.
5. Run the native room, the end-to-end key-to-door test and the prior regression suite. Verify the launch command and update the manual guide before handoff.

Proposed exclusions for this stage are the optional jump, crouch and sprint controls. Walking, gravity, collisions and interaction cover the acceptance room.

## Acceptance matrix

| Check | Required evidence |
| --- | --- |
| A05-01 | Native movement and wall collision, including bounded steps and pause/resume |
| A05-02 | Ray range and occlusion, duplicate pickup prevention, and locked/unlocked door transitions |
| A05-03 | Key-to-door scenario using the real Bullet world, including entering the exit trigger |
| A05-04 | Note and switch interaction, flashlight state, HUD/pointer behavior, and clean launch and exit |
| M05-01 through M05-07 | User walks the room, checks walls, picks up the key, unlocks the door, reads the note, toggles the flashlight, and pauses and resumes |
