"""Connect native room events, scenes and the HUD to a story slot."""

from loreengine.narrative.story import GraphError
from loreengine.runtime.backend import FIXED_STEP

from .room import make_dispatch, make_room
from .window import GameWindow


SCENES = {"room": make_room, "dispatch": make_dispatch}
TOGGLES = ("key", "door", "exit", "room_light", "flashlight")


def validate_room(story, room):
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
        type(value) not in (int, float) or not low <= value <= high
        for value, (low, high) in zip(position, bounds)
    ):
        raise GraphError("saved player position is outside the scene")
    for label, low, high in (("yaw", 0, 360), ("pitch", -85, 85)):
        angle = room.get(label)
        if type(angle) not in (int, float) or not low <= angle <= high:
            raise GraphError(f"invalid saved camera {label}")
    return room


def load_slot(slot, *, checkpoint=False):
    story, room = slot.read(checkpoint=checkpoint)
    return story, validate_room(story, room)


class StoryWindow(GameWindow):
    def __init__(self, game, story, slot):
        self.story, self.slot = story, slot
        self.pending = None
        self.notice = ""
        self._event_offset = 0
        self._story_widgets_ready = False
        super().__init__(game)
        self.chapter_label = self._text("", (0, 0.79), 0.045, "accent")
        self.objective_label = self._text("", (0, 0.69), 0.048)
        self.subtitle = self._text("", (0, -0.48), 0.048)
        self.save_status = self._text("", (0, 0.57), 0.038)
        self.help.setText("WASD Walk   E Interact   F Light   Esc Pause   F5 Save   F9 Load   F8 Checkpoint")
        for number in range(1, 10):
            self.events.accept(str(number), self.choose, [number - 1])
        self.events.accept("f5", self.save)
        self.events.accept("f9", self.load)
        self.events.accept("f8", self.load, [True])
        self._story_widgets_ready = True
        self.refresh()

    def blocked(self):
        return super().blocked() or self.story.node["kind"] in {"choice", "ending"}

    def _quit_paused(self):
        if self.story.node["kind"] == "ending":
            self.runtime.request_stop()
        else:
            super()._quit_paused()

    def _sync(self, elapsed=0):
        if self.pending is not None:
            return
        chapter, scene = self.story.chapter, self.story.scene
        was_blocked = self.blocked()
        self.story.advance(elapsed)
        for event in self.game.events[self._event_offset:]:
            self.story.event(event)
        self._event_offset = len(self.game.events)
        if not was_blocked and self.blocked():
            self.game._clear_motion()
        self._transition(chapter, scene)

    def _transition(self, chapter, scene):
        if self.story.scene != scene:
            room = self.game.snapshot()
            room.update(scene=self.story.scene, position=[0, -2.1, 0.8] if self.story.scene == "dispatch"
                        else [0, -3.7, 1.7], yaw=0.0, pitch=0.0, room_light=True)
            self.pending = self.story, room, True
            self.runtime.request_stop()
        elif self.story.chapter != chapter:
            self.save(checkpoint=True, sync=False)

    def update(self, seconds):
        ticks = self.runtime.simulation_ticks
        super().update(seconds)
        self._sync((self.runtime.simulation_ticks - ticks) * FIXED_STEP)

    def choose(self, index):
        if self.game.paused or self.game.note_open or self.pending is not None:
            return
        choices = self.story.choices()
        if 0 <= index < len(choices):
            chapter, scene = self.story.chapter, self.story.scene
            self.story.choose(choices[index][0])
            self._transition(chapter, scene)
            self.refresh()

    def save(self, checkpoint=False, sync=True):
        if sync:
            self._sync()
        if self.pending is not None:
            return
        try:
            self.slot.write(self.story, self.game.snapshot(), checkpoint=checkpoint)
            self.notice = "Checkpoint recorded" if checkpoint else "Story saved"
        except (OSError, ValueError) as exc:
            self.notice = f"Could not save: {exc}"

    def load(self, checkpoint=False):
        try:
            story, room = load_slot(self.slot, checkpoint=checkpoint)
        except (OSError, ValueError) as exc:
            self.notice = f"Could not load: {exc}"
            return
        self.pending = story, room, False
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
        kind = story.node["kind"]
        self._show_text(self.subtitle, story.node.get("subtitle", "") if kind == "delay" and not modal else "")
        if modal or kind not in {"choice", "ending"}:
            return
        self.modal.show()
        self.crosshair.hide()
        self._show_text(self.prompt, "")
        self._show_text(self.message, "")
        if kind == "choice":
            self._show_text(self.modal_title, "Dispatch")
            lines = [story.node.get("subtitle", "Choose a response."), ""]
            lines.extend(f"{number}  {label}" for number, (_, label) in enumerate(story.choices(), 1))
        else:
            self._show_text(self.modal_title, story.node["title"])
            lines = [story.node.get("subtitle", ""), "", "Q Quit    F9 Load    F8 Checkpoint"]
        self._show_text(self.modal_text, "\n".join(lines))

    def close(self):
        for text in (self.chapter_label, self.objective_label, self.subtitle, self.save_status):
            text.destroy()
        super().close()
