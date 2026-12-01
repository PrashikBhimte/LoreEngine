"""Manage confirmed Panda3D display changes and rollback in the existing window."""

from math import ceil
from time import monotonic

from panda3d.core import WindowProperties


class DisplaySettings:
    def __init__(self, menu, defaults):
        self.menu = menu
        runtime = menu.menus.game.runtime
        self.window = runtime.window
        pipe = self.window.getPipe()
        info = pipe.getDisplayInformation()
        self.desktop = pipe.getDisplayWidth(), pipe.getDisplayHeight()
        modes = {self.desktop}
        if info is not None:
            modes.update((info.getDisplayModeWidth(i), info.getDisplayModeHeight(i))
                         for i in range(info.getTotalDisplayModes()))
        self.modes = sorted((mode for mode in modes if 640 <= mode[0] <= defaults.max_width
                             and 480 <= mode[1] <= defaults.max_height), key=lambda mode: (mode[0] * mode[1], mode))
        self.fallback = (min(defaults.width, defaults.max_width, self.desktop[0]),
                         min(defaults.height, defaults.max_height, self.desktop[1]), False)
        self.available = self.modes or [self.fallback[:2]]
        self.accepted = self.fallback
        self.pending = None
        self.initial = True
        saved = menu.prefs.display
        default = (*self.available[-1], bool(self.modes))
        self.begin(saved if self.valid(saved) else default)

    def valid(self, mode):
        return (isinstance(mode, (list, tuple)) and len(mode) == 3
                and all(type(value) is int for value in mode[:2]) and type(mode[2]) is bool
                and tuple(mode[:2]) in self.available and (not mode[2] or bool(self.modes)))

    def request(self, mode):
        width, height, fullscreen = mode
        properties = WindowProperties()
        properties.setSize(width, height)
        properties.setFullscreen(fullscreen and (width, height) != self.desktop)
        properties.setUndecorated(fullscreen)
        properties.setFixedSize(False)
        properties.setOrigin(0, 0) if fullscreen else properties.setOrigin(-2, -2)
        self.window.requestProperties(properties)

    def begin(self, mode):
        self.pending = tuple(mode)
        self.deadline = monotonic() + (3 if self.initial else 12)
        self.request(self.pending)

    def matches(self):
        width, height, fullscreen = self.pending
        current = self.window.getProperties()
        return ((current.getXSize(), current.getYSize()) == (width, height)
                and bool(current.getUndecorated()) == fullscreen
                and bool(current.getFullscreen()) == (fullscreen and (width, height) != self.desktop))

    def tick(self):
        if self.pending is None:
            return
        if self.initial and self.matches():
            self.accepted, self.pending, self.initial = self.pending, None, False
        elif monotonic() >= self.deadline:
            if self.initial:
                self.initial, self.pending = False, None
                self.request(self.fallback)
            else:
                self.revert()
        elif not self.initial and self.menu.menus.route("display_confirm"):
            left = max(0, self.deadline - monotonic())
            self.menu.menus.ui.widgets.sync_value("display.seconds", f"{ceil(left)} s")
            self.menu.menus.ui.widgets.sync_value("display.time", left / 12)

    def open(self, message=""):
        width, height, fullscreen = self.accepted
        label = "Fullscreen" if fullscreen else "Windowed"
        self.menu.menus.show("Display", message or f"{width} × {height} | {label}", [
            ("Choose resolution", self.choose_resolution),
            ("Switch to windowed" if fullscreen else "Switch to fullscreen",
             (lambda: self.preview((width, height, not fullscreen))) if self.modes else None),
            ("Back", self.menu.home),
        ], back=self.menu.home)

    def choose_resolution(self, page=0):
        start = page * 4
        actions = [(f"{w} × {h}", lambda size=(w, h): self.preview((*size, self.accepted[2])))
                   for w, h in self.available[start:start + 4]]
        if page:
            actions.append(("Previous resolutions", lambda: self.choose_resolution(page - 1)))
        if start + 4 < len(self.available):
            actions.append(("More resolutions", lambda: self.choose_resolution(page + 1)))
        self.menu.menus.show("Resolution", "", [*actions, ("Back", self.open)], back=self.open)

    def preview(self, mode):
        self.initial = False
        self.begin(mode)
        self.menu.menus.show("Keep this display mode?", "Reverts after 12 seconds.",
                            [("Revert", self.revert), ("Keep", self.keep)], back=self.revert,
                            route="display_confirm", commands={"revert": self.revert, "keep": self.keep},
                            bindings={"display.seconds": ("12 s", None, ()), "display.time": (1, None, ())})

    def revert(self):
        self.pending = None
        self.request(self.accepted)
        self.return_to_settings("Restored the last accepted display mode.")

    def keep(self):
        if self.pending is None or not self.matches():
            self.revert()
            return
        try:
            self.menu.prefs.write(self.menu.prefs.play, display=self.pending)
        except OSError as exc:
            self.pending = None
            self.request(self.accepted)
            self.return_to_settings(str(exc))
            return
        self.accepted, self.pending = self.pending, None
        self.return_to_settings()

    def return_to_settings(self, message=""):
        if self.menu.menus.route("settings"):
            self.menu.home(message)
        else:
            self.open(message)
