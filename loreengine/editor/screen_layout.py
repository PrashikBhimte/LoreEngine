"""Visual canvas for the opening and main menu."""

from dataclasses import replace
from uuid import uuid4

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPen
from PySide6.QtWidgets import (
    QColorDialog, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QGraphicsItem,
    QGraphicsRectItem, QGraphicsScene, QGraphicsSimpleTextItem, QGraphicsView, QHBoxLayout, QLabel,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from loreengine.assets.screen_layout import ACTIONS, ScreenLayout, Widget


WIDTH, HEIGHT = 480, 300


def starter(screen):
    widgets = [
        Widget(uuid4(), "title", "", 0.1, 0.06, 0.8, 0.1, 0.044),
        Widget(uuid4(), "body", "", 0.1, 0.19, 0.8, 0.1, 0.029),
    ]
    actions = ("continue",) if screen == "opening" else tuple(list(ACTIONS)[1:])
    widgets.extend(Widget(uuid4(), "button", ACTIONS[action], 0.25, 0.32 + index * 0.089,
                          0.5, 0.074, 0.028, action) for index, action in enumerate(actions))
    return ScreenLayout(widgets)


def pick_color(parent, current):
    value = QColorDialog.getColor(QColor.fromRgbF(*current), parent, "Widget color",
                                  QColorDialog.ColorDialogOption.ShowAlphaChannel)
    return value.getRgbF() if value.isValid() else current


class CanvasItem(QGraphicsRectItem):
    def __init__(self, data, preview, layer):
        super().__init__(0, 0, data.width * WIDTH, data.height * HEIGHT)
        self.data = data
        self.setBrush(QBrush(QColor.fromRgbF(*data.fill) if data.kind == "button" else QColor("transparent")))
        self.setPen(QPen(QColor("#778895")))
        self.setZValue(layer)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setPos(data.x * WIDTH, data.y * HEIGHT)
        label = QGraphicsSimpleTextItem((data.text or preview or data.kind).split("\n")[0], self)
        font = QFont()
        font.setPixelSize(max(1, round(data.size * HEIGHT)))
        label.setFont(font)
        label.setBrush(QBrush(QColor.fromRgbF(*data.ink)))
        label.setPos((self.rect().width() - label.boundingRect().width()) / 2,
                     (self.rect().height() - label.boundingRect().height()) / 2)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemClipsChildrenToShape)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange:
            value.setX(max(0, min(WIDTH - self.rect().width(), value.x())))
            value.setY(max(0, min(HEIGHT - self.rect().height(), value.y())))
        return super().itemChange(change, value)

    def value(self):
        return replace(self.data, x=self.x() / WIDTH, y=self.y() / HEIGHT)


class ScreenLayoutEditor(QWidget):
    def __init__(self, screen, project, current, preview, parent=None):
        super().__init__(parent)
        self.screen, self.preview = screen, preview
        self.current = current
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
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.use)
        layout.addWidget(self.view, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.font)
        self.controls = QHBoxLayout()
        layout.addLayout(self.controls)
        for label, callback in (("Add Label", lambda: self.add("label")), ("Add Button", lambda: self.add("button")),
                                ("Edit", self.edit), ("Remove", self.remove),
                                ("Earlier", lambda: self.move(-1)), ("Later", lambda: self.move(1)),
                                ("Background", self.change_background)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            self.controls.addWidget(button)
        self.refresh_mode()
        if current:
            self.render(current.widgets)

    def refresh_mode(self):
        enabled = self.current is not None
        self.use.setVisible(not enabled)
        self.view.setVisible(enabled)
        self.font.setVisible(enabled)
        for index in range(self.controls.count()):
            self.controls.itemAt(index).widget().setVisible(enabled)
        self.status.setText("Drag widgets. Earlier and Later change layer and keyboard order."
                            if enabled else "This screen uses the legacy layout.")

    def enable(self):
        self.current = starter(self.screen)
        self.render(self.current.widgets)
        self.refresh_mode()

    def render(self, widgets, selected=None):
        self.scene.clear()
        self.scene.setBackgroundBrush(QBrush(QColor.fromRgbF(*self.background)))
        self.items = []
        preview = self.preview()
        for layer, data in enumerate(widgets):
            item = CanvasItem(data, preview.get(data.kind, ""), layer)
            self.scene.addItem(item)
            self.items.append(item)
            if data.id == selected:
                item.setSelected(True)

    def value(self):
        if self.current is None:
            return None
        return ScreenLayout([item.value() for item in self.items], self.font.currentData(), self.background)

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
        item = Widget(uuid4(), kind, "New widget", 0.1, 0.1, 0.35, 0.08, 0.028,
                      "continue" if kind == "button" else "")
        self.render([*items, item], item.id)
        self.edit()

    def remove(self):
        row = self.selected()
        if row is not None:
            items = list(self.value().widgets)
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
        form = QFormLayout(dialog)
        copy = QPlainTextEdit(item.text)
        form.addRow("Text", copy)
        action = QComboBox()
        if item.kind == "button":
            for key, label in ACTIONS.items():
                action.addItem(label, key)
            action.setCurrentIndex(action.findData(item.action))
            form.addRow("Action", action)
        fields = {}
        for name in ("x", "y", "width", "height", "size"):
            field = QDoubleSpinBox(decimals=3, minimum=0 if name in ("x", "y") else 0.001, maximum=1,
                                  singleStep=0.01, value=getattr(item, name))
            fields[name] = field
            form.addRow({"size": "Text size", "x": "X", "y": "Y"}.get(name, name.capitalize()), field)
        colors = {}
        for field, label in (("ink", "Text color"), ("fill", "Button color"), ("focus", "Focus color")):
            if field != "ink" and item.kind != "button":
                continue
            colors[field] = getattr(item, field)
            control = QPushButton("Choose…")
            control.clicked.connect(lambda _, key=field: colors.update({key: pick_color(dialog, colors[key])}))
            form.addRow(label, control)
        error = QLabel()
        error.setWordWrap(True)
        form.addRow(error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        form.addRow(buttons)

        def apply():
            try:
                items[row] = replace(item, text=copy.toPlainText(), action=action.currentData() or "",
                                     **{name: field.value() for name, field in fields.items()}, **colors)
            except ValueError as exc:
                error.setText(str(exc))
                return
            dialog.accept()

        buttons.accepted.connect(apply)
        buttons.rejected.connect(dialog.reject)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.render(items, item.id)
