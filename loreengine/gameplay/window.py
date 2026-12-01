"""Panda3D input capture and HUD for the first-person room."""

from direct.gui.DirectGui import DirectFrame, OnscreenText
from direct.showbase.DirectObject import DirectObject
from panda3d.core import TextNode, WindowProperties

from loreengine.assets.settings import PlayDefaults

PROMPTS = {"key": "Pick up brass key", "door": "Use exit door", "note": "Read note", "switch": "Flip light switch"}
NOTE_TEXT = "Maintenance log\n\nThe brass key is on the west pedestal.\nThe switch beside the exit controls the room light."
COLORS = {"light": (0.92, 0.95, 0.93, 1), "accent": (0.98, 0.78, 0.42, 1)}


class GameWindow:
    help_suffix = ""

    def __init__(self, game):
        self.game = game
        self.runtime = game.runtime
        self.window = game.runtime.window
        self.events = DirectObject()
        self._captured = False
        self._foreground = bool(self.window.getProperties().getForeground())
        self.root = self.runtime.overlay_root.attachNewNode("game HUD")
        self.crosshair = self._text("+", (0, -0.012), 0.05, "accent")
        self.inventory = self._text("", (0, 0.88), 0.052)
        self.prompt = self._text("", (0, -0.62), 0.051, "accent")
        self.message = self._text("", (0, -0.76), 0.048)
        self.help = self._text("", (0, -0.91), 0.039)
        self.modal = DirectFrame(parent=self.root, frameSize=(-0.92, 0.92, -0.52, 0.52),
                                 frameColor=(0.07, 0.11, 0.13, 0.96))
        self.modal_title = self._text("", (0, 0.35), 0.075, "accent", parent=self.modal)
        self.modal_text = self._text("", (0, 0.12), 0.056, parent=self.modal)
        self.bindings = {}
        self.configure_controls(PlayDefaults())
        self.events.accept("escape", self._escape)
        self.events.accept("q", self._quit_paused)
        self.events.accept("window-event", self._focus)
        self.runtime.set_frame_driver(self.update)
        self.refresh()

    def _escape(self):
        self.game.escape()

    def configure_controls(self, settings):
        for key in self.bindings.values():
            self.events.ignore(key)
            self.events.ignore(f"{key}-up")
        self.runtime.input.clear()
        self.bindings = dict(settings.bindings)
        self.sensitivity = settings.sensitivity
        movement = "/".join(self.binding_label(action) for action in ("forward", "left", "backward", "right"))
        self.help.setText(f"{movement} Walk   {self.binding_label('interact')} Interact   "
                          f"{self.binding_label('flashlight')} Light   Esc Pause{self.help_suffix}")
        special = {"interact": self._use, "flashlight": self._flash}
        self.runtime.input.bindings = {key: action for action, key in self.bindings.items() if action not in special}
        for action, key in self.bindings.items():
            if action in special:
                self.events.accept(key, special[action])
            else:
                self.events.accept(key, self._press, [key])
                self.events.accept(f"{key}-up", self.runtime.input.release, [key])

    def binding_label(self, action):
        key = self.bindings[action]
        return {"mouse1": "Left Mouse", "mouse2": "Middle Mouse", "mouse3": "Right Mouse"}.get(key, key.upper())

    def _text(self, text, pos, scale, color="light", parent=None):
        return OnscreenText(
            parent=parent if parent is not None else self.root, text=text, pos=pos, scale=scale,
            fg=COLORS[color], shadow=(0, 0, 0, 0.9), align=TextNode.ACenter, mayChange=True,
        )

    def _press(self, key):
        if self._foreground and not self.blocked():
            self.runtime.input.press(key)

    def blocked(self):
        return self.game.paused or self.game.note_open

    def _use(self):
        if not self.blocked():
            self.game.interact()

    def _flash(self):
        if not self.blocked():
            self.game.toggle_flashlight()

    def _quit_paused(self):
        if self.game.paused:
            self.runtime.request_stop()

    def _focus(self, window):
        if window != self.window:
            return
        foreground = bool(window.getProperties().getForeground())
        if self._foreground and not foreground:
            self.game.lose_focus()
            self._capture(False)
        self._foreground = foreground

    def _capture(self, capture):
        if self._captured == capture:
            return
        properties = WindowProperties()
        properties.setCursorHidden(capture)
        properties.setMouseMode(WindowProperties.MConfined if capture else WindowProperties.MAbsolute)
        self.window.requestProperties(properties)
        self._captured = capture
        if capture:
            self.window.movePointer(0, self.window.getXSize() // 2, self.window.getYSize() // 2)

    def update(self, seconds):
        game = self.game
        capture = self._foreground and not self.blocked()
        already_captured = self._captured
        self._capture(capture)
        if capture and already_captured:
            pointer = self.window.getPointer(0)
            x, y = self.window.getXSize() // 2, self.window.getYSize() // 2
            centered = self.window.movePointer(0, x, y)
            if centered and pointer.getInWindow():
                game.look(game.yaw - (pointer.getX() - x) * self.sensitivity,
                          game.pitch - (pointer.getY() - y) * self.sensitivity)
        if not self.blocked():
            game.update(seconds)
        self.refresh()

    @staticmethod
    def _show_text(widget, text):
        if widget.getText() != text:
            widget.setText(text)

    def refresh(self):
        game = self.game
        modal = game.note_open or game.paused
        if modal:
            self.modal.show()
            self.crosshair.hide()
            self._show_text(self.modal_title, "Maintenance note" if game.note_open else "Paused")
            self._show_text(self.modal_text, (NOTE_TEXT + "\n\nEsc Close" if game.note_open
                                              else "Esc Resume\nQ Quit"))
        else:
            self.modal.hide()
            self.crosshair.show()
        self._show_text(self.inventory, "Inventory | Brass key" if "brass" in game.inventory else "Find the brass key")
        target = game.target() if not modal else None
        prompt = "" if target == "door" and game.door_open else PROMPTS.get(target, "")
        self._show_text(self.prompt, f"[{self.binding_label('interact')}]  {prompt}" if prompt else "")
        self._show_text(self.message, game.message if game.message_time and not modal else "")

    def close(self):
        self._capture(False)
        self.events.ignoreAll()
        self.runtime.set_frame_driver(None)
        for widget in (self.crosshair, self.inventory, self.prompt, self.message, self.help, self.modal_title,
                       self.modal_text, self.modal):
            widget.destroy()
        self.root.removeNode()
