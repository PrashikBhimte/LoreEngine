"""Visual canvas for the opening and main menu."""

from dataclasses import replace
from uuid import uuid4

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QGraphicsItem,
    QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QHBoxLayout, QLabel,
    QInputDialog, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from loreengine.assets.screen_layout import ACTIONS, ANCHORS, WIDGETS, ScreenLayout, Widget, WidgetStyle
from loreengine.assets.screen_routes import BINDINGS, INPUT_FIELDS, ROUTES, ROW_ROUTES, SETTINGS_FIELDS
from loreengine.assets.story_screens import CHANNELS, STORY_SCREENS


WIDTH, HEIGHT = 480, 300


def starter(screen):
    if screen in STORY_SCREENS:
        positions = {
            "hud": (("hud.crosshair", 0.47, 0.48), ("hud.inventory", 0.08, 0.03),
                    ("story.chapter", 0.1, 0.1), ("story.objective", 0.1, 0.17),
                    ("story.subtitle", 0.16, 0.72), ("hud.prompt", 0.17, 0.79),
                    ("hud.message", 0.17, 0.86), ("hud.controls", 0.05, 0.93),
                    ("story.notice", 0.1, 0.24)),
            "choice": (("story.chapter", 0.2, 0.16), ("story.subtitle", 0.15, 0.33),
                       ("story.choices", 0.18, 0.48)),
            "ending": (("story.ending.title", 0.2, 0.19), ("story.ending.text", 0.15, 0.39),
                       ("story.notice", 0.15, 0.8)),
            "script": (("ui.title", 0.2, 0.16), ("ui.body", 0.15, 0.33),
                       ("ui.message", 0.15, 0.72)),
            "note": (("note.title", 0.2, 0.18), ("note.body", 0.15, 0.35),
                     ("note.controls", 0.25, 0.83)),
        }
        widgets = [Widget(uuid4(), "body" if channel in ("story.choices", "story.ending.text") else "label",
                          "", x, y, 0.7 if x < 0.3 else 0.06, 0.25 if channel in ("story.choices", "story.ending.text") else 0.06,
                          0.027, channel=channel) for channel, x, y in positions[screen]]
        if screen == "script":
            widgets.insert(0, Widget(uuid4(), "container", "", 0.08, 0.08, 0.84, 0.85, 0.025,
                                     fill=(0.06, 0.1, 0.13, 0.95)))
            widgets.append(Widget(uuid4(), "button", "Record signal", 0.35, 0.82, 0.3, 0.08, 0.025, "script_1"))
        return ScreenLayout(widgets, responsive=True, background=(0, 0, 0, 0))
    widgets = [
        Widget(uuid4(), "title", "", 0.1, 0.06, 0.8, 0.1, 0.044),
        Widget(uuid4(), "body", "", 0.1, 0.19, 0.8, 0.1, 0.029),
    ]
    if screen in ROUTES:
        return route_starter(screen, widgets)
    actions = ("continue",) if screen == "opening" else ("new_game", "load", "about", "credits", "licenses",
                                                        "settings", "quit")
    widgets.extend(Widget(uuid4(), "button", ACTIONS[action], 0.25, 0.32 + index * 0.089,
                          0.5, 0.074, 0.028, action) for index, action in enumerate(actions))
    return ScreenLayout(widgets)


def route_starter(screen, widgets):
    _, actions, _ = ROUTES[screen]
    if screen in ROW_ROUTES:
        widgets.append(Widget(uuid4(), "action_list", "", 0.12, 0.31, 0.76, 0.50, 0.020))
    if screen == "settings":
        controls = [(field.title(), "slider", f"settings.{field}") for field in SETTINGS_FIELDS]
        controls += [("Resolution", "dropdown", "display.resolution"), ("Fullscreen", "toggle", "display.fullscreen")]
        controls += [(field.title(), "key_capture", f"settings.key.{field}") for field in INPUT_FIELDS]
        for index, (label, kind, channel) in enumerate(controls):
            widgets.append(Widget(uuid4(), kind, label, 0.07 + (index // 6) * 0.49, 0.32 + (index % 6) * 0.078,
                                  0.37, 0.055, 0.018, channel=channel))
    if screen in ("loading", "display_confirm"):
        text, progress = (("loading.status", "loading.progress") if screen == "loading"
                          else ("display.seconds", "display.time"))
        widgets.extend((Widget(uuid4(), "label", "", 0.13, 0.38, 0.74, 0.08, 0.022, channel=text),
                        Widget(uuid4(), "progress", "", 0.22, 0.55, 0.56, 0.07, 0.025, channel=progress)))
    if screen == "pause":
        widgets.extend(Widget(uuid4(), "button", ACTIONS[action], 0.26, 0.32 + index * 0.09,
                              0.48, 0.07, 0.023, action) for index, action in enumerate(actions))
    else:
        step = 0.8 / len(actions)
        widgets.extend(Widget(uuid4(), "button", ACTIONS[action], 0.1 + index * step, 0.86,
                              step * 0.94, 0.07, 0.021, action) for index, action in enumerate(actions))
    return ScreenLayout(widgets, responsive=True)


def pick_color(parent, current):
    value = QColorDialog.getColor(QColor.fromRgbF(*current), parent, "Widget color",
                                  QColorDialog.ColorDialogOption.ShowAlphaChannel)
    return value.getRgbF() if value.isValid() else current


class CanvasItem(QGraphicsRectItem):
    def __init__(self, data, styled, rect, canvas_width, preview, layer, editable, image=None):
        x, y, width, height = rect
        super().__init__(0, 0, width * canvas_width, height * HEIGHT)
        self.data = data
        self.editable = editable
        self.canvas_width = canvas_width
        self.setBrush(QBrush(QColor.fromRgbF(*styled.fill) if data.kind in WIDGETS[3:] else QColor("transparent")))
        self.setPen(QPen(QColor("#778895")))
        self.setZValue(layer)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, editable)
        self.setPos(x * canvas_width, y * HEIGHT)
        if image is not None and not image.isNull():
            pixmap = image.scaled(max(1, round(self.rect().width())), max(1, round(self.rect().height())),
                                  Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            artwork = QGraphicsPixmapItem(pixmap, self)
            artwork.setPos((self.rect().width() - pixmap.width()) / 2,
                           (self.rect().height() - pixmap.height()) / 2)
            return
        label = QGraphicsSimpleTextItem((data.text or preview or data.kind).split("\n")[0], self)
        font = QFont()
        font.setPixelSize(max(1, round(styled.size * HEIGHT)))
        label.setFont(font)
        label.setBrush(QBrush(QColor.fromRgbF(*styled.ink)))
        label.setPos((self.rect().width() - label.boundingRect().width()) / 2,
                     (self.rect().height() - label.boundingRect().height()) / 2)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemClipsChildrenToShape)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:
            value.setX(max(0, min(self.canvas_width - self.rect().width(), value.x())))
            value.setY(max(0, min(HEIGHT - self.rect().height(), value.y())))
        return super().itemChange(change, value)

    def value(self):
        if not self.editable:
            return self.data
        if abs(self.x() - self.data.x * self.canvas_width) < 1e-8 and abs(self.y() - self.data.y * HEIGHT) < 1e-8:
            return self.data
        return replace(self.data, x=self.x() / self.canvas_width, y=self.y() / HEIGHT)


class ScreenLayoutEditor(QWidget):
    def __init__(self, screen, project, current, preview, parent=None):
        super().__init__(parent)
        self.screen, self.preview = screen, preview
        self.project = project
        self.current = current
        self.styles = dict(current.styles) if current else {}
        self.fallback_fonts = current.fallback_fonts if current else ()
        self.images = {}
        self.background = current.background if current else starter(screen).background
        self.items = []
        self.scene = QGraphicsScene(0, 0, WIDTH, HEIGHT, self)
        self.view = QGraphicsView(self.scene)
        self.view.setFixedSize(WIDTH + 6, HEIGHT + 6)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.font = QComboBox()
        self.font.addItem("Engine default font", None)
        for item in project.assets.values():
            if item.kind == "font":
                self.font.addItem(item.name, str(item.id))
        if current and current.font:
            index = self.font.findData(str(current.font))
            if index < 0:
                self.font.addItem("Missing font", str(current.font))
                index = self.font.count() - 1
            self.font.setCurrentIndex(index)
        self.status = QLabel()
        self.use = QPushButton("Create Editable Layout")
        self.use.clicked.connect(self.enable)
        self.use_default = QPushButton("Use Default Layout")
        self.use_default.clicked.connect(self.disable)
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.use)
        layout.addWidget(self.use_default)
        layout.addWidget(self.view, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.font)
        self.responsive = QCheckBox("Use responsive canvas and anchors")
        self.responsive.setChecked(current.responsive if current else False)
        self.aspect = QComboBox()
        for label, ratio in (("Editing canvas", WIDTH / HEIGHT), ("4:3 preview", 4 / 3),
                             ("16:9 preview", 16 / 9), ("21:9 preview", 21 / 9)):
            self.aspect.addItem(label, ratio)
        options = QHBoxLayout()
        options.addWidget(self.responsive)
        options.addWidget(self.aspect)
        layout.addLayout(options)
        self.aspect.currentIndexChanged.connect(self.redraw)
        self.responsive.toggled.connect(self.redraw)
        self.controls = QHBoxLayout()
        layout.addLayout(self.controls)
        self.kind = QComboBox()
        for kind in (("body", *WIDGETS[2:]) if screen in STORY_SCREENS else WIDGETS[2:]):
            if screen in STORY_SCREENS and kind not in (("label", "button", "container", "image", "scroll", "list")
                                                         if screen == "script" else ("label", "container", "image", "scroll", "list")):
                continue
            if kind == "action_list" and screen not in ROW_ROUTES:
                continue
            self.kind.addItem(kind.replace("_", " ").title(), kind)
        self.controls.addWidget(self.kind)
        for label, callback in (("Add", lambda: self.add(self.kind.currentData())),
                                ("Edit", self.edit), ("Remove", self.remove),
                                ("Earlier", lambda: self.move(-1)), ("Later", lambda: self.move(1)),
                                ("Background", self.change_background)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            self.controls.addWidget(button)
        styling = QHBoxLayout()
        layout.addLayout(styling)
        self.style_button = QPushButton("Save Selected Appearance as Style…")
        self.font_button = QPushButton("Fallback Fonts…")
        self.style_button.clicked.connect(self.save_style)
        self.font_button.clicked.connect(self.edit_fallbacks)
        styling.addWidget(self.style_button)
        styling.addWidget(self.font_button)
        self.refresh_mode()
        if current:
            self.render(current.widgets)

    def refresh_mode(self):
        enabled = self.current is not None
        self.use.setVisible(not enabled)
        self.use_default.setVisible(enabled)
        self.view.setVisible(enabled)
        self.font.setVisible(enabled)
        for widget in (self.responsive, self.aspect, self.style_button, self.font_button):
            widget.setVisible(enabled)
        for index in range(self.controls.count()):
            self.controls.itemAt(index).widget().setVisible(enabled)
        self.status.setText("Drag widgets. Earlier and Later change layer and keyboard order."
                            if enabled else "This screen uses the legacy layout.")

    def enable(self):
        self.current = starter(self.screen)
        self.render(self.current.widgets)
        self.refresh_mode()

    def disable(self):
        if QMessageBox.question(self, "Use Default Layout", "Discard this authored layout?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self.current = None
        self.scene.clear()
        self.items = []
        self.styles.clear()
        self.fallback_fonts = ()
        self.background = starter(self.screen).background
        self.font.setCurrentIndex(0)
        self.refresh_mode()

    def render(self, widgets, selected=None):
        layout = self.make_layout(widgets)
        aspect = self.aspect.currentData()
        width = HEIGHT * aspect
        resolved = layout.resolve(aspect)
        self.scene.clear()
        self.scene.setSceneRect(0, 0, width, HEIGHT)
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        self.scene.setBackgroundBrush(QBrush(QColor.fromRgbF(*self.background)))
        self.items = []
        preview = self.preview()
        for layer, (data, (styled, rect)) in enumerate(zip(layout.widgets, resolved)):
            editable = self.aspect.currentIndex() == 0 and data.parent is None and (
                not layout.responsive or data.anchor == "proportional")
            if data.image is not None and data.image not in self.images:
                try:
                    self.images[data.image] = QPixmap(str(self.project.path(data.image, "texture")))
                except (OSError, ValueError):
                    self.images[data.image] = None
            item = CanvasItem(data, styled, rect, width, preview.get(data.kind, ""), layer, editable,
                              self.images.get(data.image))
            self.scene.addItem(item)
            self.items.append(item)
            if data.id == selected:
                item.setSelected(True)

    def value(self):
        if self.current is None:
            return None
        return self.make_layout([item.value() for item in self.items])

    def make_layout(self, widgets):
        return ScreenLayout(widgets, self.font.currentData(), self.background, tuple(self.styles.items()),
                            self.fallback_fonts, self.responsive.isChecked())

    def redraw(self):
        if self.current is not None:
            self.render([item.value() for item in self.items])

    def save_style(self):
        row = self.selected()
        if row is None:
            return
        item = self.items[row].value()
        name, accepted = QInputDialog.getText(self, "Save Widget Style", "Style name")
        if accepted and name.strip() and len(name.strip()) <= 80 and (name in self.styles or len(self.styles) < 32):
            self.styles[name.strip()] = WidgetStyle(item.ink, item.fill, item.focus, item.size)
            items = [widget.value() for widget in self.items]
            items[row] = replace(item, style=name.strip())
            self.render(items, item.id)

    def edit_fallbacks(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Fallback Fonts")
        form = QFormLayout(dialog)
        boxes = []
        for index in range(4):
            box = QComboBox()
            box.addItem("None", None)
            for entry in self.project.assets.values():
                if entry.kind == "font":
                    box.addItem(entry.name, str(entry.id))
            if index < len(self.fallback_fonts):
                existing = str(self.fallback_fonts[index])
                if box.findData(existing) < 0:
                    box.addItem("Missing font", existing)
                box.setCurrentIndex(box.findData(existing))
            form.addRow(f"Fallback {index + 1}", box)
            boxes.append(box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        form.addRow(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.fallback_fonts = tuple(dict.fromkeys(box.currentData() for box in boxes if box.currentData()))

    def selected(self):
        selection = self.scene.selectedItems()
        return self.items.index(selection[0]) if selection else None

    def change_background(self):
        self.background = pick_color(self, self.background)
        self.scene.setBackgroundBrush(QBrush(QColor.fromRgbF(*self.background)))

    def add(self, kind):
        items = list(self.value().widgets)
        if len(items) >= 100:
            return
        image = next((record.id for record in self.project.assets.values() if record.kind == "texture"), None)
        if kind == "image" and image is None:
            QMessageBox.information(self, "Image Widget", "Import a PNG or JPEG first.")
            return
        default_action = ROUTES[self.screen][1][0] if self.screen in ROUTES else (
            "script_1" if self.screen == "script" else "continue")
        item = Widget(uuid4(), kind, kind.replace("_", " ").title(), 0.1, 0.1, 0.35, 0.12, 0.028,
                      default_action if kind == "button" else "", image=image if kind == "image" else None,
                      options=("First option", "Second option") if kind in ("dropdown", "list") else ())
        self.render([*items, item], item.id)
        self.edit()

    def remove(self):
        row = self.selected()
        if row is not None:
            items = list(self.value().widgets)
            if any(item.parent == items[row].id for item in items):
                QMessageBox.information(self, "Remove Container", "Reparent or remove its children first.")
                return
            del items[row]
            self.render(items)

    def move(self, step):
        row = self.selected()
        if row is not None and 0 <= row + step < len(self.items):
            items = list(self.value().widgets)
            item = items.pop(row)
            items.insert(row + step, item)
            self.render(items, item.id)

    def edit(self):
        row = self.selected()
        if row is None:
            return
        items = list(self.value().widgets)
        item = items[row]
        dialog = QDialog(self)
        dialog.setWindowTitle("Widget Properties")
        dialog.resize(460, 580)
        outer = QVBoxLayout(dialog)
        scroller = QScrollArea()
        scroller.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        scroller.setWidget(content)
        outer.addWidget(scroller)
        copy = QPlainTextEdit(item.text)
        form.addRow("Text", copy)
        action = QComboBox()
        if item.kind == "button":
            keys = (ROUTES[self.screen][1] if self.screen in ROUTES else
                    tuple(f"script_{number}" for number in range(1, 5)) if self.screen == "script"
                    else ("continue", "new_game", "load", "about", "credits", "licenses", "settings", "quit"))
            for key in keys:
                action.addItem(ACTIONS[key], key)
            action.setCurrentIndex(action.findData(item.action))
            form.addRow("Action", action)
        parent = QComboBox()
        parent.addItem("Screen", None)
        for container in items:
            if container.kind == "container" and container.id != item.id:
                parent.addItem(container.text or "Container", str(container.id))
        if item.parent is not None:
            parent.setCurrentIndex(parent.findData(str(item.parent)))
        form.addRow("Parent container", parent)
        anchor = QComboBox()
        anchor.addItems(ANCHORS)
        anchor.setCurrentText(item.anchor)
        form.addRow("Horizontal anchor", anchor)
        style = QComboBox()
        style.addItem("Custom appearance", "")
        for name in self.styles:
            style.addItem(name, name)
        style.setCurrentIndex(style.findData(item.style))
        form.addRow("Appearance style", style)
        flow = QComboBox()
        flow.addItems(("free", "row", "column"))
        flow.setCurrentText(item.flow)
        image = QComboBox()
        for entry in self.project.assets.values():
            if entry.kind == "texture":
                image.addItem(entry.name, str(entry.id))
        if item.image:
            index = image.findData(str(item.image))
            if index < 0:
                image.addItem("Missing image", str(item.image))
                index = image.count() - 1
            image.setCurrentIndex(index)
        if item.kind == "image":
            form.addRow("Texture asset", image)
        if item.kind == "container":
            form.addRow("Child layout", flow)
        channel = QComboBox()
        channel.setEditable(True)
        channel.addItem("")
        if self.screen in ROUTES and item.kind in ("label", "body"):
            channel.addItem("screen.message")
        for name, compatible in BINDINGS.get(self.screen, {}).items():
            if item.kind in compatible:
                channel.addItem(name)
        if self.screen in STORY_SCREENS and item.kind in ("label", "body"):
            for name in CHANNELS[self.screen]:
                channel.addItem(name)
        channel.setCurrentText(item.channel)
        options = QPlainTextEdit("\n".join(item.options))
        options.setPlaceholderText("One option or row per line")
        if item.kind in ("slider", "progress", "dropdown", "toggle", "key_capture", "label", "body"):
            form.addRow("Value channel", channel)
        if item.kind in ("dropdown", "list"):
            form.addRow("Options or rows", options)
        fields = {}
        names = ["x", "y", "width", "height", "size"]
        if item.kind == "container":
            names.append("padding")
        if item.kind in ("slider", "progress", "toggle", "dropdown"):
            names.append("value")
        for name in names:
            field = QDoubleSpinBox(decimals=3, minimum=0 if name in ("x", "y") else 0.001, maximum=1,
                                  singleStep=0.01, value=getattr(item, name))
            if name in ("padding", "value"):
                field.setMinimum(0)
                field.setValue(getattr(item, name))
            if name == "padding":
                field.setMaximum(0.49)
            fields[name] = field
            form.addRow({"size": "Text size", "x": "X", "y": "Y"}.get(name, name.capitalize()), field)
        colors = {}
        for field, label in (("ink", "Text color"), ("fill", "Button color"), ("focus", "Focus color")):
            if field != "ink" and item.kind not in WIDGETS[3:]:
                continue
            colors[field] = getattr(item, field)
            control = QPushButton("Choose…")
            control.clicked.connect(lambda _, key=field: colors.update({key: pick_color(dialog, colors[key])}))
            form.addRow(label, control)
        error = QLabel()
        error.setWordWrap(True)
        outer.addWidget(error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        outer.addWidget(buttons)

        def apply():
            try:
                candidate = replace(item, text=copy.toPlainText(), action=action.currentData() or "",
                                    parent=parent.currentData(), anchor=anchor.currentText(), style=style.currentData(),
                                    flow=flow.currentText(), image=image.currentData() if item.kind == "image" else None,
                                    channel=channel.currentText().strip(),
                                    options=tuple(line.strip() for line in options.toPlainText().splitlines() if line.strip()),
                                    **{name: field.value() for name, field in fields.items()}, **colors)
                updated = [*items]
                updated[row] = candidate
                self.make_layout(updated)
            except ValueError as exc:
                error.setText(str(exc))
                return
            items[row] = candidate
            dialog.accept()

        buttons.accepted.connect(apply)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.render(items, item.id)
