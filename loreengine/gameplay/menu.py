"""Native, keyboard- and mouse-operable screens in the gameplay window."""

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectScrolledFrame, OnscreenText
from direct.showbase.DirectObject import DirectObject
from panda3d.core import CardMaker, TextNode, Texture

from .window import COLORS
from .widgets import ScreenWidgets


BACKGROUND = (0.055, 0.085, 0.105, 1)
PANEL = (0.065, 0.101, 0.125, 0.95)
BUTTON = (0.13, 0.20, 0.23, 1)
FOCUS = (0.31, 0.27, 0.17, 1)
DISABLED = (0.63, 0.68, 0.69, 1)


class ScreenArt:
    def __init__(self, parent):
        card = CardMaker("screen artwork")
        card.setFrame(-1, 1, -1, 1)
        self.node = parent.attachNewNode(card.generate(), -20)
        self.ratio = 1
        self.node.hide()

    def show(self, image, window):
        if image is None:
            self.node.hide()
            self.node.clearTexture()
            return
        texture = Texture("presentation artwork")
        if not texture.load(image):
            raise ValueError("Could not display presentation artwork.")
        self.node.setTexture(texture)
        self.ratio = image.getXSize() / image.getYSize()
        self.resize(window)
        self.node.show()

    def resize(self, window):
        if window.getYSize():
            aspect = window.getXSize() / window.getYSize()
            self.node.setScale(max(aspect, self.ratio), 1, max(1, aspect / self.ratio))


class NativeMenu:
    def __init__(self, runtime):
        self.window = runtime.window
        self.root = runtime.overlay_root.attachNewNode("story menu")
        self.background = DirectFrame(parent=self.root, frameSize=(-8, 8, -1, 1),
                                      frameColor=BACKGROUND, sortOrder=-30)
        self.art = ScreenArt(self.root)
        self.panel = DirectFrame(parent=self.root, frameSize=(-1.02, 1.02, -0.96, 0.96), frameColor=PANEL)
        self.page = None
        self.events = DirectObject()
        self.buttons, self.actions = [], []
        self.button_colors = []
        self.widgets = ScreenWidgets(self)
        self.authored = None
        self.aspect = 0
        self.scroller = None
        self.focus = 0
        self.root.hide()

    @property
    def visible(self):
        return not self.root.isHidden()

    def show(self, title, body, actions, *, art=None, over_scene=False, focus=0, layout=None, fonts=(), images=None,
             preserve_values=False, bindings=None, rows=()):
        self.clear_page()
        if not preserve_values:
            self.widgets.values.clear()
        self.authored = (title, body, dict(actions), art, over_scene, layout, fonts, images or {}, bindings, rows) if layout else None
        self.aspect = self.window.getXSize() / max(1, self.window.getYSize())
        self.page = DirectFrame(parent=self.panel, frameColor=(0, 0, 0, 0))
        if over_scene:
            self.background.hide()
        else:
            self.background.show()
        self.art.show(art, self.window)
        self.resize(self.window)
        self.background["frameColor"] = layout.background if layout else BACKGROUND
        self.panel["frameColor"] = (0, 0, 0, 0) if layout else PANEL
        if layout:
            self.widgets.build(layout, title, body, self.authored[2], fonts, images or {}, self.aspect,
                               bindings=bindings, rows=rows)
        else:
            self.build_default(title, body, actions)
        self.root.show()
        self.bind_navigation(focus)

    def build_default(self, title, body, actions):
        self.actions = [action for _, action in actions]
        heading = OnscreenText(parent=self.page, text=title, pos=(0, 0.81), scale=0.064, wordwrap=27,
                               fg=COLORS["accent"], align=TextNode.ACenter)
        # Leave room for wrapped project titles and preserve a readable body above the buttons.
        top = min(0.68, 0.81 - 0.077 * heading.textNode.getNumRows())
        first = -0.76 + (len(actions) - 1) * 0.145
        if body:
            self.add_body(body, top, first + 0.085)
        for index, (label, action) in enumerate(actions):
            button = DirectButton(
                parent=self.page, text=label, pos=(0, 0, first - index * 0.145),
                frameSize=(-0.86, 0.86, -0.059, 0.059), frameColor=BUTTON,
                text_scale=0.043, text_pos=(0, -0.014), text_wordwrap=36,
                text_fg=COLORS["light"] if action else DISABLED,
                relief=DGG.FLAT, pressEffect=False, state=DGG.NORMAL if action else DGG.DISABLED,
                clickSound=None, rolloverSound=None, command=self.activate, extraArgs=[index],
            )
            if action:
                button.bind(DGG.ENTER, lambda _, selected=index: self.select(selected))
            self.buttons.append(button)
            self.button_colors.append((BUTTON, FOCUS))

    def bind_navigation(self, focus):
        available = [index for index, action in enumerate(self.actions) if action]
        if available:
            self.select(focus if focus in available else available[0])
        for key, step in (("tab", 1), ("arrow_down", 1), ("shift-tab", -1), ("arrow_up", -1)):
            self.events.accept(key, self.move, [step])
        for key in ("enter", "space"):
            self.events.accept(key, self.activate)
        self.events.accept("arrow_left", self.adjust, [-1])
        self.events.accept("arrow_right", self.adjust, [1])
        for key, direction in (("wheel_up", -1), ("wheel_down", 1), ("page_up", -4), ("page_down", 4)):
            self.events.accept(key, self.scroll, [direction])
        self.events.accept("window-event", self.resize)

    def add_body(self, body, top, bottom):
        font_scale = 0.048
        self.scroller = DirectScrolledFrame(
            parent=self.page, frameSize=(-0.90, 0.90, bottom, top), scrollBarWidth=0.055,
            frameColor=(0.035, 0.060, 0.075, 0.78), borderWidth=(0.01, 0.01),
        )
        content = OnscreenText(parent=self.scroller.getCanvas(), text=body, pos=(-0.84, top - 0.075),
                               align=TextNode.ALeft, fg=COLORS["light"], scale=font_scale, wordwrap=32)
        text_bottom = top - 0.12 - content.textNode.getNumRows() * font_scale * content.textNode.getLineHeight()
        self.scroller["canvasSize"] = (-0.90, 0.82, min(bottom, text_bottom), top)

    def resize(self, window):
        if window == self.window and window.getYSize():
            aspect = window.getXSize() / window.getYSize()
            layout = self.authored[5] if self.authored else None
            self.panel.setSx(aspect if layout and layout.responsive else min(1, aspect / 1.05))
            self.art.resize(window)
            if layout and abs(aspect - self.aspect) > 0.0001:
                title, body, actions, art, over_scene, _, fonts, images, bindings, rows = self.authored
                self.show(title, body, actions.items(), art=art, over_scene=over_scene, focus=self.focus,
                          layout=layout, fonts=fonts, images=images, preserve_values=True, bindings=bindings, rows=rows)

    def select(self, index):
        self.focus = index
        for button_index, button in enumerate(self.buttons):
            normal, focused = self.button_colors[button_index]
            button["frameColor"] = focused if button_index == index else normal
        self.widgets.reveal(index)

    def move(self, step):
        if self.widgets.capturing:
            return
        available = [index for index, action in enumerate(self.actions) if action]
        if available:
            index = available.index(self.focus)
            self.select(available[(index + step) % len(available)])

    def activate(self, index=None):
        if self.actions and not self.widgets.capturing:
            action = self.actions[self.focus if index is None else index]
            if action:
                action()

    def scroll(self, direction):
        self.widgets.scroll(direction)
        if self.scroller is not None:
            bar = self.scroller.verticalScroll
            bar.setValue(min(1, max(0, bar.getValue() + 0.06 * direction)))

    def adjust(self, direction):
        action = self.widgets.keyboard.get(self.focus)
        if action is not None and not self.widgets.capturing:
            action(direction)

    def clear_page(self):
        self.events.ignoreAll()
        self.widgets.clear()
        for button in self.buttons:
            button.destroy()
        self.buttons.clear()
        self.button_colors.clear()
        self.actions.clear()
        self.scroller = None
        if self.page is not None:
            self.page.destroy()
            self.page = None

    def hide(self):
        self.clear_page()
        self.authored = None
        self.art.show(None, self.window)
        self.root.hide()

    def destroy(self):
        self.hide()
        self.background.destroy()
        self.panel.destroy()
        self.root.removeNode()
