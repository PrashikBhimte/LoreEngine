# Python behaviour SDK

Put the script under the project's `scripts/` directory and attach it to an entity. Define a `Script` class inheriting `Behaviour`. See the working [rotation example](../../examples/rotate.py).

```python
from loreengine.sdk import Behaviour, exposed


class Script(Behaviour):
    speed = exposed(45.0, minimum=-360.0, maximum=360.0)

    def on_start(self, context):
        self.cube = context.entity

    def on_update(self, seconds):
        self.cube.rotate(heading=self.speed * seconds)
```

Expose literal `bool`, `int`, `float` or `str` properties. Numeric fields accept optional bounds. Inspector overrides are saved in the scene and applied before `on_start`. The runtime creates one instance per attached entity and executes each approved file once per Play session. Starting a new session reads and compiles the source again.

## Lifecycle and contacts

- `on_start(context)` runs when the session begins. `on_update(seconds)` runs once per fixed simulation step before Bullet. `on_stop()` releases session resources and can run after a partially failed start, so guard resources you initialize there.
- `on_collision_enter(contact)` and `on_collision_exit(contact)` report rigid-body contact transitions. `on_trigger_enter(contact)` and `on_trigger_exit(contact)` report overlaps with a scene entity configured with a `TriggerBox`. `contact.other` is the other entity handle.
- Callback exceptions are reported with the script path and entity. The failing behaviour is disabled and its subscriptions and timers are released. Other behaviours continue.

## Context and entity handles

| API | Behaviour |
| --- | --- |
| `context.entity`, `context.get(uuid)`, `context.find(name)` | Get the attached entity, look up a stable ID, or find the first entity with a matching name. An unknown name returns `None`. |
| `entity.transform`, `entity.set_transform(pose)` | Read or update the live local transform. Position is in meters, rotation uses XYZW quaternions, and rigid bodies require unit runtime scale. |
| `entity.rotate(heading=0, pitch=0, roll=0)` | Add local Euler angles in degrees. |
| `entity.velocity`, `entity.apply_impulse((x, y, z))` | Read native Bullet velocity or apply a central impulse to a dynamic rigid body. |
| `entity.set_light_color((r, g, b, a))` | Set the attached native light color. |
| `context.action(name)` | Read held input actions such as `forward`, `backward`, `left` and `right`. Focus the play viewport first. |
| `context.play_audio(asset_id)` | Play an imported PCM WAV by UUID on Windows. A new effect replaces the previous effect and can play alongside music. |
| `context.play_music(asset_id, loop=True)`, `context.stop_music()` | Start, replace or stop the current music track. Pass `loop=False` to play once. Music stops when the runtime closes. |
| `context.set_audio_gain(bus, gain)`, `context.get_audio_gain(bus)` | Set or read live linear gain on `master`, `music` or `effects`. Gains range from 0 to 1 and start at 1 each session. |
| `context.subscribe(name, callback)`, `context.emit(name, payload)` | Listen for a named event and queue its delivery for the next step. Subscribe returns an unsubscribe function. |
| `context.after(seconds, callback)` | Run a one-shot simulation timer. The timer returns a cancellation function and waits while Play is paused. |

Project open and Inspector review read source without executing it. Play shows the source to approve and runs only the approved snapshot. Scripts run with the editor's user permissions. Keep callbacks short because they run on the simulation thread.

## Music authoring

Use **Assets → Import WAV…** to import a PCM track and record its provenance. Select the track, audition with **Preview WAV**, and use **Copy Audio ID** for the stable project asset reference. Convert that text with `UUID()` in a reviewed behaviour. Trigger playback from a lifecycle callback, timer or event. A playback call loads the track into memory, so avoid repeating it every frame. PCM data is limited to 64 MiB per WAV.

The [music example](../../examples/music.py) accepts the UUID in its Inspector `audio_id` property and demonstrates looping, gain changes, timed stop and one-shot playback. Review the source before approving it for Play or standalone export.

## First-person room interactions

In the first-person room fixture, `on_interact(self, context)` runs when the player presses E on the attached exit door. Use `context.has_item("brass")` to check the key, `context.open_door()` to clear the passage, and `context.notify(message)` to show an interaction message. The callback owns the condition for opening the scripted door. Test the before-key and after-key cases in first-person room play.

## Authored script screen and saved state

Create **Game Presentation → Story Screens → Script Screen**. Its `ui.title`, `ui.body` and `ui.message` text channels are controlled by approved Python. Up to four buttons may call `script_1` through `script_4`. Register callbacks with `context.ui_on(action, callback)`. Use `context.ui_set(channel, text)`, `context.ui_get(channel)`, `context.ui_show(visible=True)` and `context.ui_visible()` to control the screen. `ui_show` requires an authored Script Screen. Esc closes it. Button callbacks run through the same reviewed script session and exception handling as other behavior callbacks.

`context.state(key, default=None)` and `context.set_state(key, value)` store up to 64 short named scalar values in the existing story save. Existing saves without custom state load as an empty dictionary. Values may be bool, int, finite float or text up to 500 characters. This state survives scene transitions. See [Signal terminal](../../examples/scripts/signal_terminal.py) for an interaction using both the screen and saved state.

Project Settings now contains walk speed, interaction range and a switch for legacy world signs. Older projects keep the previous values. The fixed IDs for the original room remain a compatibility adapter; project behavior should use `context.entity`, `context.find(name)` or stable authored IDs for its own entities.
For authored world text, `context.world_label(text, (x, y, z), scale)` attaches a label to the scene for this script session. The runtime removes it when the behavior or scene closes. The Signal terminal example uses this while legacy world signs are off.
