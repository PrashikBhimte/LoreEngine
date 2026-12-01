"""Per-player audio and gameplay controls for a project story."""

from dataclasses import asdict, replace
import logging
from time import monotonic

from direct.showbase.DirectObject import DirectObject

from loreengine.assets.project import _atomic_json, read_json
from loreengine.assets.settings import BINDABLE_KEYS, PlayDefaults

from .display import DisplaySettings


LOG = logging.getLogger(__name__)
ACTION_LABELS = dict(forward="Move forward", backward="Move back", left="Move left", right="Move right",
                     interact="Interact", flashlight="Flashlight")


class PlayerPreferences:
    def __init__(self, directory, defaults):
        self.path = directory / "player-preferences.json"
        self.defaults = defaults
        self.play = defaults
        self.display = None
        try:
            data = read_json(self.path)
            if not isinstance(data, dict) or data.get("version") != 1:
                raise ValueError("Unsupported player preferences version.")
            self.play = PlayDefaults(**data["play"])
            self.display = data.get("display")
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError) as exc:
            LOG.warning("Using authored player defaults: %s", exc)

    def write(self, play, *, display=None):
        mode = self.display if display is None else list(display)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        _atomic_json(self.path, {"version": 1, "play": asdict(play), "display": mode})
        self.play, self.display = play, mode


class SettingsMenu:
    def __init__(self, menus, prefs, defaults):
        self.menus = menus
        self.prefs = prefs
        self.capture = DirectObject()
        self.pending_play = None
        self.pending_display = None
        self.save_after = 0
        self.display = DisplaySettings(self, defaults)

    def apply(self, play=None):
        game = self.menus.game
        play = play or self.pending_play or self.prefs.play
        for bus in ("master", "music", "effects"):
            game.runtime.set_audio_gain(bus, getattr(play, bus))
        if game.hud is not None:
            game.hud.configure_controls(play)

    def save(self, play, return_to):
        self.flush()
        try:
            self.prefs.write(play)
            self.apply()
        except (OSError, ValueError) as exc:
            return_to(str(exc))
        else:
            return_to()

    def home(self, message=""):
        self.flush()
        back = self.menus.pause if self.menus.game.session is not None else self.menus.main
        presentation = self.menus.presentation
        self.menus.show(presentation.settings_title or "Settings", message or presentation.settings_text, [
            ("Display", self.display.open), ("Audio", self.audio), ("Controls", self.controls),
            ("Reset audio and controls", self.reset),
            ("Back", back),
        ], back=back, route="settings", commands={"reset_settings": self.reset, "back": back},
                        bindings=self.live_bindings() if self.menus.route("settings") else None)

    def live_bindings(self):
        play = self.pending_play or self.prefs.play
        display = self.display
        width, height, fullscreen = display.accepted
        modes = display.available
        index = modes.index((width, height)) if (width, height) in modes else 0
        last = max(1, len(modes) - 1)
        return {
            **{f"settings.{field}": (getattr(play, field), lambda value, name=field: self.adjust(name, value), ())
               for field in ("master", "music", "effects", "sensitivity")},
            **{f"settings.key.{action}": (key, lambda value, name=action: self.adjust_key(name, value), ())
               for action, key in play.bindings.items()},
            "display.resolution": (index / last,
                                   lambda value: self.preview_display((*modes[round(value * last)], fullscreen)),
                                   tuple(f"{w} x {h}" for w, h in modes)),
            "display.fullscreen": (float(fullscreen),
                                   lambda value: self.preview_display((width, height, bool(value))), ()),
        }

    def preview_display(self, mode):
        self.flush()
        self.pending_display = mode

    def start_display_preview(self, mode):
        if self.display.valid(mode):
            self.display.preview(mode)
        else:
            self.home("That display mode is unavailable.")

    def adjust(self, field, value):
        play = self.pending_play or self.prefs.play
        if field == "sensitivity":
            value = max(0.025, value)
            self.menus.ui.widgets.sync_value("settings.sensitivity", value)
        self.queue(replace(play, **{field: value}))

    def adjust_key(self, action, key):
        play = self.pending_play or self.prefs.play
        try:
            self.queue(replace(play, bindings=play.bindings | {action: key}))
        except ValueError:
            self.menus.ui.widgets.sync_value(f"settings.key.{action}", play.bindings[action])
            self.menus.ui.widgets.sync_value("screen.message", f"{key.upper()} is already assigned.")

    def queue(self, play):
        self.pending_play = play
        self.apply(play)
        self.save_after = monotonic() + 0.25

    def flush(self):
        if self.pending_play is None:
            return
        play, self.pending_play = self.pending_play, None
        try:
            self.prefs.write(play)
        except OSError as exc:
            self.apply()
            for channel, (value, _, _) in self.live_bindings().items():
                self.menus.ui.widgets.sync_value(channel, value)
            self.menus.ui.widgets.sync_value("screen.message", str(exc))
            LOG.warning("Could not persist player settings: %s", exc)

    def tick(self):
        if self.pending_play is not None and monotonic() >= self.save_after:
            self.flush()
        if self.pending_display is not None:
            mode, self.pending_display = self.pending_display, None
            if self.menus.active_route == "settings":
                self.start_display_preview(mode)
        self.display.tick()

    def audio(self, message=""):
        actions = []
        for bus in ("master", "music", "effects"):
            value = getattr(self.prefs.play, bus)
            actions.append((f"{bus.capitalize()} | {value:.0%}", lambda name=bus: self.level(name)))
        self.menus.show("Audio", message, [*actions, ("Back", self.home)], back=self.home)

    def level(self, field, message=""):
        value = getattr(self.prefs.play, field)
        step = 0.025 if field == "sensitivity" else 0.05
        low = 0.025 if field == "sensitivity" else 0
        label = "Look sensitivity" if field == "sensitivity" else f"{field.capitalize()} volume"
        back = self.controls if field == "sensitivity" else self.audio
        def set_level(next_value):
            self.save(replace(self.prefs.play, **{field: round(next_value, 3)}),
                      lambda error="": self.level(field, error))
        self.menus.show(label, message or f"{value:.1%}", [
            ("Decrease", lambda: set_level(max(low, value - step))),
            ("Increase", lambda: set_level(min(1, value + step))), ("Back", back),
        ], back=back)

    def controls(self, message=""):
        self.menus.show("Controls", message, [
            ("Bindings", self.bindings), ("Look sensitivity", lambda: self.level("sensitivity")),
            ("Back", self.home),
        ], back=self.home)

    def bindings(self, message=""):
        self.capture.ignoreAll()
        self.menus.show("Bindings", message, [
            (f"{label} | {self.prefs.play.bindings[action].upper()}", lambda name=action: self.bind(name))
            for action, label in ACTION_LABELS.items()
        ] + [("Back", self.controls)], back=self.controls)

    def bind(self, action):
        self.menus.show(ACTION_LABELS[action], "Press a letter or mouse button. Escape cancels.", [],
                        back=self.bindings)
        for key in BINDABLE_KEYS:
            self.capture.accept(key, self.assign, [action, key])

    def assign(self, action, key):
        self.capture.ignoreAll()
        bindings = self.prefs.play.bindings | {action: key}
        try:
            updated = replace(self.prefs.play, bindings=bindings)
        except ValueError:
            self.bindings(f"{key.upper()} is already assigned.")
            return
        self.save(updated, self.bindings)

    def reset(self):
        self.save(self.prefs.defaults, self.home)
