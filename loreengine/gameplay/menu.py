"""Native, keyboard- and mouse-operable screens in the gameplay window."""

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectScrolledFrame, OnscreenText
from direct.showbase.DirectObject import DirectObject
from panda3d.core import CardMaker, TextNode, Texture

from .window import COLORS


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
        self.scroller = None
        self.focus = 0
        self.root.hide()

    @property
    def visible(self):
        return not self.root.isHidden()

    def show(self, title, body, actions, *, art=None, over_scene=False, focus=0, layout=None, font=None):
        self.clear_page()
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
            self.build_layout(layout, title, body, dict(actions), font)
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

    def build_layout(self, layout, title, body, actions, font):
        content = {"title": title, "body": body}
        typeface = {"font": font} if font is not None else {}
        button_face = {"text_font": font} if font is not None else {}
        for layer, item in enumerate(layout.widgets):
            width, height, size = 2 * item.width, 2 * item.height, 2 * item.size
            x, z = 2 * item.x - 1 + width / 2, 1 - 2 * item.y - height / 2
            if item.kind != "button":
                OnscreenText(parent=self.page, text=item.text or content.get(item.kind, ""), pos=(x, z),
                             scale=size, wordwrap=width / size, fg=item.ink, sort=layer, **typeface)
                continue
            index = len(self.buttons)
            self.actions.append(actions[item.action])
            button = DirectButton(
                parent=self.page, pos=(x, 0, z), text=item.text, text_fg=item.ink, text_scale=size,
                text_pos=(0, -size / 3), text_wordwrap=width / size,
                frameSize=(-width / 2, width / 2, -height / 2, height / 2),
                frameColor=item.fill, relief=DGG.FLAT, sortOrder=layer, pressEffect=False,
                clickSound=None, rolloverSound=None, command=self.activate, extraArgs=[index], **button_face,
            )
            button.bind(DGG.ENTER, lambda _, selected=index: self.select(selected))
            self.buttons.append(button)
            self.button_colors.append((item.fill, item.focus))

    def bind_navigation(self, focus):
        available = [index for index, action in enumerate(self.actions) if action]
        if available:
            self.select(focus if focus in available else available[0])
        for key, step in (("tab", 1), ("arrow_down", 1), ("shift-tab", -1), ("arrow_up", -1)):
            self.events.accept(key, self.move, [step])
        for key in ("enter", "space"):
            self.events.accept(key, self.activate)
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
            self.panel.setSx(min(1, window.getXSize() / window.getYSize() / 1.05))
            self.art.resize(window)

    def select(self, index):
        self.focus = index
        for button_index, button in enumerate(self.buttons):
            normal, focused = self.button_colors[button_index]
            button["frameColor"] = focused if button_index == index else normal

    def move(self, step):
        available = [index for index, action in enumerate(self.actions) if action]
        if available:
            index = available.index(self.focus)
            self.select(available[(index + step) % len(available)])

    def activate(self, index=None):
        if self.actions:
            action = self.actions[self.focus if index is None else index]
            if action:
                action()

    def scroll(self, direction):
        if self.scroller is not None:
            bar = self.scroller.verticalScroll
            bar.setValue(min(1, max(0, bar.getValue() + 0.06 * direction)))

    def clear_page(self):
        self.events.ignoreAll()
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
        self.art.show(None, self.window)
        self.root.hide()

    def destroy(self):
        self.hide()
        self.background.destroy()
        self.panel.destroy()
        self.root.removeNode()
