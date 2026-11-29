"""Camera and subtitle timeline for the currently open project story."""

from copy import deepcopy

from PySide6.QtCore import QElapsedTimer, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QSlider, QStyle, QStyleOptionSlider,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from loreengine.narrative.cinematic import Track

from .story_tools import button


class Timeline(QSlider):
    def __init__(self):
        super().__init__(Qt.Orientation.Horizontal)
        self.track = None
        self.setMinimumHeight(36)
        self.setToolTip("Blue ticks mark camera keyframes. Gold spans mark subtitle cues.")

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.track is None:
            return
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        controls = QStyle.ComplexControl.CC_Slider
        style = self.style()
        groove = style.subControlRect(controls, option, QStyle.SubControl.SC_SliderGroove, self)
        handle = style.subControlRect(controls, option, QStyle.SubControl.SC_SliderHandle, self)
        start = groove.left() + handle.width() / 2
        span = groove.width() - handle.width()
        scale = span / self.track.duration
        painter = QPainter(self)
        painter.setPen(QPen(QColor("#65b9ee"), 2))
        for time, _, _ in self.track.frames:
            x = round(start + scale * time)
            painter.drawLine(x, 3, x, 9)
        painter.setPen(QPen(QColor("#dda95a"), 3))
        for first, last, _ in self.track.cues:
            painter.drawLine(round(start + scale * first), self.height() - 5,
                             round(start + scale * last), self.height() - 5)
        painter.end()


class Sequencer(QWidget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.camera = None
        self.track = None
        self.names, self.name = QComboBox(), QLineEdit(placeholderText="New sequence name")
        self.duration = QDoubleSpinBox(minimum=0.05, maximum=600, decimals=3, value=4)
        self.frames = self.table("Time", "X", "Y", "Z", "Heading", "Pitch", "Roll")
        self.cues = self.table("Start", "End", "Subtitle")
        self.scrub = Timeline()
        self.caption, self.message = QLabel(), QLabel()
        self.caption.setWordWrap(True)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=33)
        self.timer.timeout.connect(self.tick)
        self.names.currentTextChanged.connect(self.load)
        self.scrub.valueChanged.connect(self.preview)
        layout = QVBoxLayout(self)
        self.row(layout, self.names, self.name, button("New sequence", self.add))
        self.row(layout, QLabel("Duration (s)"), self.duration, button("Apply timeline", self.apply),
                 button("Assign to node", self.assign), button("Clear assignment", self.unassign))
        for table, title in ((self.frames, "Camera keyframes"), (self.cues, "Subtitle cues")):
            self.row(layout, QLabel(title),
                     button("Add row", lambda checked=False, table=table: self.append(table)),
                     button("Remove row", lambda checked=False, table=table: self.remove(table)))
            layout.addWidget(table)
        self.row(layout, button("Preview", self.play), button("Stop", self.stop), self.scrub)
        layout.addWidget(self.caption)
        layout.addWidget(self.message)

    @staticmethod
    def row(layout, *widgets):
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget)
        layout.addLayout(row)

    @staticmethod
    def table(*labels):
        widget = QTableWidget(0, len(labels))
        widget.setHorizontalHeaderLabels(labels)
        widget.horizontalHeader().setStretchLastSection(True)
        return widget

    def sync(self):
        key = self.names.currentText()
        self.names.blockSignals(True)
        self.names.clear()
        self.names.addItems(list(self.panel.table("sequences")))
        if self.names.findText(key) >= 0:
            self.names.setCurrentText(key)
        self.names.blockSignals(False)
        self.load(self.names.currentText())
        self.setEnabled(bool(self.panel.node()))

    def load(self, key):
        self.stop()
        data = self.panel.table("sequences").get(key)
        self.frames.setRowCount(0)
        self.cues.setRowCount(0)
        self.message.setText(f"Node sequence: {self.panel.node().get('sequence', 'None')}")
        self.track = None
        self.scrub.track = None
        self.scrub.update()
        if data is None:
            self.scrub.setRange(0, 0)
            return
        try:
            self.track = Track.parse(data)
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.scrub.track = self.track
        self.duration.setValue(self.track.duration)
        for time, pos, hpr in self.track.frames:
            self.append(self.frames, (time, *pos, *hpr))
        for cue in self.track.cues:
            self.append(self.cues, cue)
        self.scrub.blockSignals(True)
        self.scrub.setRange(0, round(self.track.duration * 1000))
        self.scrub.setValue(0)
        self.scrub.blockSignals(False)

    @staticmethod
    def append(table, values=()):
        row = table.rowCount()
        table.insertRow(row)
        for index, value in enumerate(values):
            table.setItem(row, index, QTableWidgetItem(str(value)))

    @staticmethod
    def remove(table):
        if table.currentRow() >= 0:
            table.removeRow(table.currentRow())

    @staticmethod
    def values(table):
        for row in range(table.rowCount()):
            yield [item.text() if (item := table.item(row, column)) else ""
                   for column in range(table.columnCount())]

    def add(self):
        name = self.name.text().strip()
        if not name or name in self.panel.table("sequences"):
            self.message.setText("Enter a unique sequence name.")
            return
        data = deepcopy(self.panel.data)
        data.setdefault("sequences", {})[name] = {
            "duration": 4,
            "frames": [
                {"time": 0, "position": [-2, -3, 2], "hpr": [-20, -8, 0]},
                {"time": 4, "position": [2, -3, 2], "hpr": [20, -8, 0]},
            ],
            "cues": [{"start": 0, "end": 2, "text": "Arrival"}],
        }
        self.panel.edit("Add sequence", data)
        self.names.setCurrentText(name)
        self.name.clear()

    def apply(self):
        name = self.names.currentText()
        if not name:
            return
        try:
            track = {
                "duration": self.duration.value(),
                "frames": [{"time": float(t), "position": [float(v) for v in coords[:3]],
                            "hpr": [float(v) for v in coords[3:]]}
                           for t, *coords in self.values(self.frames)],
                "cues": [{"start": float(start), "end": float(end), "text": title.strip()}
                         for start, end, title in self.values(self.cues)],
            }
            Track.parse(track)
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        data = deepcopy(self.panel.data)
        data["sequences"][name] = track
        self.panel.edit("Edit cinematic timeline", data)

    def assign(self):
        if self.names.currentText():
            self.set_assignment(self.names.currentText())

    def unassign(self):
        self.set_assignment("")

    def set_assignment(self, name):
        data = deepcopy(self.panel.data)
        node = data["nodes"][self.panel.node_id]
        self.panel.optional_text(node, "sequence", name)
        self.panel.edit("Change node sequence", data)

    def preview(self, milliseconds):
        viewport = self.panel.window.viewport
        if self.track is None or viewport.preview is None or viewport.playing:
            return
        self.camera = viewport.preview.camera
        pos, hpr, caption = self.track.sample(milliseconds / 1000)
        self.camera.setPosHpr(*pos, *hpr)
        self.caption.setText(f"{milliseconds / 1000:.2f} s   {caption}")
        viewport.request_frame()

    def play(self):
        if self.track is None:
            return
        self.scrub.setValue(0)
        self.preview(0)
        self.clock.start()
        self.timer.start()

    def tick(self):
        elapsed = self.clock.elapsed()
        if elapsed >= self.scrub.maximum():
            self.stop()
        else:
            self.scrub.setValue(elapsed)

    def stop(self):
        self.timer.stop()
        viewport = self.panel.window.viewport
        if self.camera is not None and viewport.preview is not None and self.camera == viewport.preview.camera:
            viewport.update_camera()
        self.camera = None
        self.caption.clear()
