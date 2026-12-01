"""Connect native room events, scenes and the HUD to a story slot."""

import json
import logging
from time import monotonic

from loreengine.narrative.story import GraphError
from loreengine.runtime.backend import FIXED_STEP

from .scenes import SCENES
from .window import GameWindow


LOG = logging.getLogger(__name__)
TOGGLES = ("key", "door", "exit", "room_light", "flashlight")


def validate_room(story, room, *, authored=False):
    if not isinstance(room, dict) or room.get("scene") != story.scene:
        raise GraphError("saved room does not match the story scene")
    for flag in TOGGLES:
        if type(room.get(flag)) is not bool:
            raise GraphError(f"invalid saved room flag: {flag}")
    if room["door"] and not room["key"] or room["exit"] and not room["door"]:
        raise GraphError("invalid saved key, door and exit sequence")
    position = room.get("position")
    bounds = ((-4.88, 4.88), (-4.88, 8.53), (0.3, 2.5)) if story.scene == "room" else (
        (-3.9, 3.9), (-3.9, 3.9), (0.3, 2.5),
    )
    if not isinstance(position, list) or len(position) != 3 or any(
        type(value) not in (int, float) or not -1e9 <= value <= 1e9
        or (not authored and not low <= value <= high)
        for value, (low, high) in zip(position, bounds)
    ):
        raise GraphError("saved player position is outside the scene")
    for label, low, high in (("yaw", 0, 360), ("pitch", -85, 85)):
        angle = room.get(label)
        if type(angle) not in (int, float) or not low <= angle <= high:
            raise GraphError(f"invalid saved camera {label}")
    return room


def load_slot(slot, *, checkpoint=False, authored=False, slot_id=None):
    story, room = slot.read(checkpoint=checkpoint, slot_id=slot_id)
    return story, validate_room(story, room, authored=authored)


class StoryWindow(GameWindow):
    def __init__(self, game, story, slot, *, debug=False, managed=False, authored=False,
                 chapter_autosave=False, menus=None):
        self.story, self.slot = story, slot
        self.pending = None
        self.notice = ""
        self._event_offset = 0
        self._story_widgets_ready = False
        self.debug = debug
        self.managed = managed
        self.authored = authored
        self.chapter_autosave, self.menus = chapter_autosave, menus
        self._last_debug = None
        self._next_debug = 0
        self._entry = None
        self.track = None
        self.sequence_time = 0
        self.caption = ""
        super().__init__(game)
        self.chapter_label = self._text("", (0, 0.79), 0.045, "accent")
        self.objective_label = self._text("", (0, 0.69), 0.048)
        self.subtitle = self._text("", (0, -0.48), 0.048)
        self.save_status = self._text("", (0, 0.57), 0.038)
        self.help.setText("WASD Walk   E Interact   F Light   Esc Pause   F5 Save   F9 Load   F8 Checkpoint")
        for number in range(1, 10):
            self.events.accept(str(number), self.choose, [number - 1])
        self.events.accept("f5", self.quick_save)
        self.events.accept("f9", self.load)
        self.events.accept("f8", self.load, [True])
        self._story_widgets_ready = True
        self._sync_sequence()
        self.refresh()

    def blocked(self):
        return super().blocked() or self.track is not None or self.story.node["kind"] in {"choice", "ending"}

    def _press(self, key):
        if key == "s" and self.menus is None and self._foreground and self.game.paused and not self.game.note_open:
            self.save()
        else:
            super()._press(key)

    def _sync_sequence(self):
        if self._entry != self.story.entry and self.pending is None:
            self._entry = self.story.entry
            self.track = self.story.graph.sequences.get(self.story.node.get("sequence"))
            if self.track is not None:
                self.game._clear_motion()
                self.sequence_time = 0
                self._sample_sequence()

    def _sample_sequence(self):
        pos, hpr, self.caption = self.track.sample(self.sequence_time)
        self.runtime.view_camera.setPosHpr(self.runtime.scene_root, *pos, *hpr)

    def _end_sequence(self):
        self.track = None
        self.caption = ""
        self.runtime.view_camera.setPosHpr(0, 0, 0, 0, 0, 0)

    def _publish(self):
        now = monotonic()
        if not self.debug or now < self._next_debug:
            return
        state = self.story.snapshot()
        state.update(chapter=self.story.chapter, objective=self.story.node["objective"],
                     objective_text=self.story.graph.objectives[self.story.node["objective"]],
                     sequence=self.story.node.get("sequence") if self.track else None,
                     sequence_time=round(self.sequence_time, 2) if self.track else None)
        if state["remaining"] is not None:
            state["remaining"] = round(state["remaining"], 2)
        line = json.dumps(state, ensure_ascii=True, separators=(",", ":"))
        if line != self._last_debug:
            self._last_debug, self._next_debug = line, now + 0.1
            if len(line) <= 16000:
                print(f"LORE_STORY {line}", flush=True)

    def _quit_paused(self):
        if self.menus is not None:
            return
        if self.story.node["kind"] == "ending":
            self.runtime.request_stop()
        else:
            super()._quit_paused()

    def _sync(self, elapsed=0):
        if self.pending is not None:
            return
        chapter, scene = self.story.chapter, self.story.scene
        was_blocked = self.blocked()
        self.story.advance(elapsed, stop_at_chapter_change=True)
        if self.story.chapter == chapter:
            for event in self.game.events[self._event_offset:]:
                self._event_offset += 1
                self.story.event(event)
                if self.story.chapter != chapter:
                    break
        if not was_blocked and self.blocked():
            self.game._clear_motion()
        self._transition(chapter, scene)

    def _transition(self, chapter, scene):
        if self.story.scene != scene:
            room = self.game.snapshot()
            room.update(scene=self.story.scene, position=[0, -2.1, 0.8] if self.story.scene == "dispatch"
                        else [0, -3.7, 1.7], yaw=0.0, pitch=0.0, room_light=True)
            self.pending = self.story, room, True
            if not self.managed:
                self.runtime.request_stop()
        elif self.story.chapter != chapter:
            self.record_chapter_entry()

    def record_chapter_entry(self):
        checkpoint_ok = self.save(checkpoint=True, sync=False)
        if self.chapter_autosave:
            autosave_ok = self.save(slot_id="autosave", sync=False)
            if not checkpoint_ok and autosave_ok:
                self.notice = "Autosaved. Could not write checkpoint."

    def _escape(self):
        if self.menus is None or self.game.note_open:
            super()._escape()
        else:
            self.menus.pause_back()

    def update(self, seconds):
        ticks = self.runtime.simulation_ticks
        in_sequence = self.track is not None
        super().update(seconds)
        if in_sequence:
            if not super().blocked() and self._foreground:
                self.sequence_time += max(0, seconds)
                if self.sequence_time >= self.track.duration:
                    self._end_sequence()
                else:
                    self._sample_sequence()
        elif not super().blocked():
            self._sync((self.runtime.simulation_ticks - ticks) * FIXED_STEP)
            self._sync_sequence()
        self.refresh()
        self._publish()

    def choose(self, index):
        if self.track is not None or self.game.paused or self.game.note_open or self.pending is not None:
            return
        choices = self.story.choices()
        if 0 <= index < len(choices):
            chapter, scene = self.story.chapter, self.story.scene
            self.story.choose(choices[index][0])
            self._transition(chapter, scene)
            self._sync_sequence()
            self.refresh()

    def quick_save(self):
        if self.menus is None or not self.game.paused:
            self.save()

    def save(self, checkpoint=False, sync=True, *, slot_id=None):
        if sync and self.track is None:
            self._sync()
            self._sync_sequence()
        if self.pending is not None:
            return False
        label = "checkpoint" if checkpoint else "autosave" if slot_id == "autosave" else "manual save"
        try:
            self.slot.write(self.story, self.game.snapshot(), checkpoint=checkpoint, slot_id=slot_id)
            self.notice = "Checkpoint recorded" if checkpoint else "Autosaved" if slot_id == "autosave" else "Story saved"
            return True
        except (OSError, ValueError) as exc:
            LOG.warning("Could not write %s: %s", self.slot.path(checkpoint, slot_id=slot_id), exc)
            self.notice = f"Could not write {label}."
            return False

    def load(self, checkpoint=False):
        if self.menus is not None and self.game.paused:
            return
        try:
            story, room = load_slot(self.slot, checkpoint=checkpoint, authored=self.authored)
        except FileNotFoundError:
            self.notice = "No checkpoint yet." if checkpoint else "No manual save yet. Press F5 to save."
            return
        except (OSError, ValueError) as exc:
            LOG.warning("Could not load %s: %s", self.slot.path(checkpoint), exc)
            self.notice = "Could not load checkpoint." if checkpoint else "Could not load manual save."
            return
        self.pending = story, room, False
        if not self.managed:
            self.runtime.request_stop()

    def refresh(self):
        super().refresh()
        if not self._story_widgets_ready:
            return
        story = self.story
        self._show_text(self.chapter_label, story.graph.chapters[story.chapter]["title"])
        self._show_text(self.objective_label, story.graph.objectives[story.node["objective"]])
        self._show_text(self.save_status, self.notice)
        modal = super().blocked()
        if self.game.paused and not self.game.note_open:
            self._show_text(self.modal_text, "Esc Resume\nS Save story\nQ Quit")
        kind = story.node["kind"]
        caption = self.caption if self.track else story.node.get("subtitle", "") if kind in {"event", "delay"} else ""
        self._show_text(self.subtitle, caption if not modal else "")
        if self.track and not modal:
            self.crosshair.hide()
            self._show_text(self.prompt, "")
        if modal or self.track or kind not in {"choice", "ending"}:
            return
        self.modal.show()
        self.crosshair.hide()
        self._show_text(self.prompt, "")
        self._show_text(self.message, "")
        if kind == "choice":
            self._show_text(self.modal_title, story.graph.chapters[story.chapter]["title"] if self.managed else "Dispatch")
            lines = [story.node.get("subtitle", "Choose a response."), ""]
            lines.extend(f"{number}  {label}" for number, (_, label) in enumerate(story.choices(), 1))
        else:
            self._show_text(self.modal_title, story.node["title"])
            controls = "Esc Menu" if self.menus is not None else "Q Quit"
            lines = [story.node.get("subtitle", ""), "", f"{controls}    F9 Load    F8 Checkpoint"]
        self._show_text(self.modal_text, "\n".join(lines))

    def close(self):
        for text in (self.chapter_label, self.objective_label, self.subtitle, self.save_status):
            text.destroy()
        super().close()
