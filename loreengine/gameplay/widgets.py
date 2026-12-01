"""Native controls for authored screen documents."""

from dataclasses import replace
from functools import partial

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectOptionMenu, DirectScrolledFrame, DirectSlider, OnscreenText
from direct.showbase.DirectObject import DirectObject
from panda3d.core import Texture, TextNode

from loreengine.assets.settings import BINDABLE_KEYS


class ScreenWidgets:
    def __init__(self, menu):
        self.menu = menu
        self.capture = DirectObject()
        self.values = {}
        self.listeners = {}
        self.keyboard = {}
        self.scrollbars = {}
        self.row_focus = {}
        self.capturing = False

    def select_font(self, fonts, text):
        probe = TextNode("font coverage")
        for font in fonts:
            probe.setFont(font)
            if all(not char.strip() or probe.hasExactCharacter(char) for char in text):
                return font
        return fonts[0] if fonts else None

    def build(self, layout, title, body, actions, fonts, images, aspect, *, bindings=None, rows=()):
        content = {"title": title, "body": body}
        self.bindings = bindings or {}
        for channel, (value, _, _) in self.bindings.items():
            self.values.setdefault(channel, value)
        for layer, (item, (left, top, w, h)) in enumerate(layout.resolve(aspect)):
            width, height, size = 2 * w, 2 * h, 2 * item.size
            x, z = 2 * left - 1 + w, 1 - 2 * top - h
            text = item.text or content.get(item.kind, "")
            if item.channel in self.bindings and self.bindings[item.channel][2]:
                item = replace(item, options=self.bindings[item.channel][2])
            font = self.select_font(fonts, text + "".join(item.options))
            text_font = {"text_font": font} if font is not None else {}
            font_arg = {"font": font} if font is not None else {}
            common = dict(parent=self.menu.page, pos=(x, 0, z),
                          frameSize=(-width / 2, width / 2, -height / 2, height / 2),
                          frameColor=item.fill, sortOrder=layer)
            text_args = dict(text=text, text_fg=item.ink, text_scale=size, text_pos=(0, -size / 3),
                             text_wordwrap=width / size, **text_font)
            if item.kind in ("title", "body", "label"):
                label = OnscreenText(parent=self.menu.page, text=text, pos=(x, z), scale=size,
                                     wordwrap=width / size, fg=item.ink, sort=layer, mayChange=True, **font_arg)
                if item.channel in self.bindings:
                    def update(value, label=label, prefix=item.text):
                        label.setText(f"{prefix} {value}".strip())
                    update(self.values[item.channel])
                    self.listeners.setdefault(item.channel, []).append(update)
            elif item.kind == "container":
                DirectFrame(**common)
            elif item.kind == "image":
                image = images[item.image]
                texture = Texture("widget artwork")
                texture.load(image)
                ratio = image.getXSize() / image.getYSize()
                canvas_aspect = aspect if layout.responsive else min(1, aspect / 1.05)
                inner_width = min(width, height * ratio / max(canvas_aspect, 0.1))
                inner_height = min(height, width * canvas_aspect / ratio)
                common["frameSize"] = (-inner_width / 2, inner_width / 2, -inner_height / 2, inner_height / 2)
                common["frameColor"] = (1, 1, 1, 1)
                DirectFrame(frameTexture=texture, **common)
            elif item.kind in ("scroll", "list"):
                self.add_scroll(item, text, common, width, height, size, font_arg)
            elif item.kind == "action_list":
                self.add_rows(item, rows, common, width, height, size, text_font)
            else:
                self.add_control(item, actions, common, text_args, size)

    def sync_value(self, channel, value, source=None):
        if self.values.get(channel) == value:
            return
        self.values[channel] = value
        for listener in self.listeners.get(channel, ()):
            if listener is not source:
                listener(value)

    def change_value(self, channel, value, source=None):
        if self.values[channel] == value:
            return
        self.sync_value(channel, value, source)
        setter = self.bindings.get(channel, (None, None, ()))[1]
        if setter is not None:
            setter(value)

    def add_control(self, item, actions, common, text_args, size):
        index = len(self.menu.buttons)
        channel = item.channel or item.id
        initial = self.values.setdefault(channel, "" if item.kind == "key_capture" else item.value)
        listener = None
        relief = dict(relief=DGG.FLAT, pressEffect=False, clickSound=None, rolloverSound=None)
        activate = lambda: None
        if item.kind == "slider":
            widget = DirectSlider(range=(0, 1), value=initial, scrollSize=0.05,
                                  thumb_frameColor=item.focus, **common)
            listener = widget.setValue
            widget["command"] = lambda: self.change_value(channel, widget.getValue(), listener)
            self.keyboard[index] = lambda step: widget.setValue(max(0, min(1, widget.getValue() + 0.05 * step)))
            if item.text:
                font = text_args.get("text_font")
                OnscreenText(parent=widget, text=item.text, scale=size, fg=item.ink,
                             pos=(0, common["frameSize"][3] + 0.015), **({"font": font} if font else {}))
        elif item.kind == "dropdown":
            maximum = len(item.options) - 1
            widget = DirectOptionMenu(items=list(item.options), initialitem=round(initial * maximum),
                                      popupMarkerBorder=(0.016, 0.016), **common, **text_args, **relief)
            listener = lambda value: widget.set(round(value * maximum), False)
            widget["command"] = lambda value: self.change_value(channel, widget.selectedIndex / max(1, maximum), listener)
            self.keyboard[index] = lambda step: widget.set((widget.selectedIndex + step) % len(item.options))
            activate = lambda: self.keyboard[index](1)
        elif item.kind == "progress":
            widget = DirectFrame(**common)
            left, right, bottom, top = common["frameSize"]
            fill = DirectFrame(parent=widget, frameColor=item.focus)
            font = text_args.get("text_font")
            label = OnscreenText(parent=widget, pos=(0, -size / 3), scale=size, fg=item.ink,
                                 **({"font": font} if font else {}))
            def update(value):
                fill["frameSize"] = (left, left + (right - left) * value, bottom, top)
                label.setText(f"{item.text} {value:.0%}".strip())
            update(initial)
            self.listeners.setdefault(channel, []).append(update)
            return
        else:
            widget = DirectButton(command=self.menu.activate, extraArgs=[index], **common, **text_args, **relief)
            if item.kind == "button":
                activate = actions[item.action]
                if activate is None:
                    widget["state"] = DGG.DISABLED
            elif item.kind == "toggle":
                listener = lambda value: widget.__setitem__("text", f"{item.text}  {'On' if value >= 0.5 else 'Off'}")
                listener(initial)
                activate = lambda: self.change_value(channel, float(self.values[channel] < 0.5))
            else:
                listener = lambda value: widget.__setitem__("text", f"{item.text}  {value.upper()}".strip())
                listener(initial)
                activate = partial(self.begin_capture, widget, channel, listener)
        if listener is not None:
            self.listeners.setdefault(channel, []).append(listener)
        self.add_focus(widget, item, activate)

    def add_focus(self, widget, item, action):
        index = len(self.menu.buttons)
        if action is not None:
            widget.bind(DGG.ENTER, lambda _: self.menu.select(index))
        self.menu.buttons.append(widget)
        self.menu.actions.append(action)
        self.menu.button_colors.append((item.fill, item.focus))
        return index

    def add_rows(self, item, rows, common, width, height, size, text_font):
        frame = DirectScrolledFrame(scrollBarWidth=min(0.05, width / 5), borderWidth=(0, 0), **common)
        row_height = min(height, max(0.08, size * 3.0))
        half = width / 2
        right = half - min(0.05, width / 5)
        overflow = max(0, row_height * len(rows) - height)
        frame["canvasSize"] = (-half, right, -height / 2 - overflow, height / 2)
        for row, (name, action) in enumerate(rows):
            index = len(self.menu.buttons)
            button = DirectButton(
                parent=frame.getCanvas(), text=name, text_fg=item.ink, text_scale=size,
                text_pos=((right - half) / 2, 0), text_wordwrap=(right + half) / size,
                pos=(0, 0, height / 2 - (row + 0.5) * row_height),
                frameSize=(-half, right, -row_height / 2, row_height / 2), frameColor=item.fill,
                relief=DGG.FLAT, pressEffect=False, state=DGG.NORMAL if action else DGG.DISABLED,
                clickSound=None, rolloverSound=None, command=self.menu.activate, extraArgs=[index], **text_font,
            )
            self.add_focus(button, item, action)
            self.scrollbars[index] = frame.verticalScroll
            self.row_focus[index] = (frame.verticalScroll, row * row_height, row_height, height, overflow)

    def reveal(self, index):
        row = self.row_focus.get(index)
        if row is None or not row[4]:
            return
        bar, top, row_height, height, overflow = row
        start = bar.getValue() * overflow
        if top < start:
            bar.setValue(top / overflow)
        elif top + row_height > start + height:
            bar.setValue((top + row_height - height) / overflow)

    def add_scroll(self, item, text, common, width, height, size, font_arg):
        frame = DirectScrolledFrame(scrollBarWidth=min(0.05, width / 5), borderWidth=(0, 0), **common)
        upper = height / 2
        wrap = max(1, (width - 0.06) / size)
        lines = "\n".join(item.options) if item.kind == "list" else text
        content = OnscreenText(parent=frame.getCanvas(), text=lines, scale=size, wordwrap=wrap,
                               align=TextNode.ALeft, fg=item.ink, pos=(-width / 2 + 0.015, upper - size), **font_arg)
        bottom = upper - size * (1 + content.textNode.getNumRows() * content.textNode.getLineHeight())
        frame["canvasSize"] = (-width / 2, width / 2 - min(0.05, width / 5), min(-upper, bottom), upper)
        index = self.add_focus(frame, item, lambda: self.scroll(4))
        self.scrollbars[index] = frame.verticalScroll
        channel = ("scroll", item.id)
        frame.verticalScroll.setValue(self.values.setdefault(channel, 0))
        frame.verticalScroll["command"] = lambda: self.sync_value(channel, frame.verticalScroll.getValue())
        self.keyboard[index] = self.scroll

    def scroll(self, direction):
        bar = self.scrollbars.get(self.menu.focus)
        if bar is not None:
            bar.setValue(max(0, min(1, bar.getValue() + direction * 0.08)))

    def begin_capture(self, widget, channel, listener):
        self.clear_capture()
        self.capturing = True
        widget["text"] = "Press a key or mouse button"
        def finish(key=None):
            self.clear_capture()
            if key is not None and key != self.values[channel]:
                self.change_value(channel, key)
                return
            listener(self.values[channel])
        self.capture.accept("escape", finish)
        for key in BINDABLE_KEYS:
            self.capture.accept(key, finish, [key])

    def clear_capture(self):
        self.capture.ignoreAll()
        self.capturing = False

    def clear(self):
        self.clear_capture()
        self.listeners.clear()
        self.keyboard.clear()
        self.scrollbars.clear()
        self.row_focus.clear()
