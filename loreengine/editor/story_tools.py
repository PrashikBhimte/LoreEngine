"""Project story authoring backed by the editor undo history."""

from copy import deepcopy
import json
from weakref import proxy

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPen, QUndoCommand
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QGraphicsScene, QGraphicsView, QLabel, QLineEdit,
    QListWidget, QPlainTextEdit, QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from loreengine.assets.project import _atomic_json, read_json
from loreengine.gameplay.scenes import project_graph, story_scenes


def edges(node):
    if node.get("kind") == "event" and isinstance(node.get("events"), dict):
        return [(key, node["events"], key) for key in node["events"]]
    if node.get("kind") == "delay":
        return [("Timed", node, "next")]
    if node.get("kind") == "choice" and isinstance(node.get("choices"), dict):
        return [(key, item, "next") for key, item in node["choices"].items() if isinstance(item, dict)]
    return []


class StoryEdit(QUndoCommand):
    def __init__(self, panel, label, after):
        super().__init__(label)
        self.panel = proxy(panel)
        self.before, self.after = panel.data, after

    def redo(self):
        self.panel.replace(self.after)

    def undo(self):
        self.panel.replace(self.before)


class GraphView(QGraphicsView):
    def __init__(self, panel):
        super().__init__(QGraphicsScene(panel))
        self.panel = panel

    def mousePressEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        while item is not None and item.data(0) is None:
            item = item.parentItem()
        if event.button() == Qt.MouseButton.LeftButton and item is not None:
            self.panel.pick(item.data(0))
        super().mousePressEvent(event)


def button(label, action):
    widget = QPushButton(label)
    widget.clicked.connect(action)
    return widget


class StoryTools(QTabWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.data, self.node_id, self.pending, self.path = None, None, None, None
        self.load_error = ""
        self.graph = None
        self.dirty = False
        self.saved_data = None
        self.view = GraphView(self)
        self.edge = QComboBox()
        self.connect_edge = button("Connect to node", self.arm)
        self.chapter_scene = QComboBox()
        self.assign_scene = button("Apply Chapter Scene", self.apply_chapter_scene)
        self.start_node = button("Set as Story Start", self.apply_start)
        self.destination = QLabel()
        self.destination.setTextFormat(Qt.TextFormat.PlainText)
        self.edge.currentIndexChanged.connect(self.show_destination)
        self.status = QLabel()
        self.addTab(self.page(self.view, self.edge, self.connect_edge, self.destination,
                              self.form(("Chapter scene", self.chapter_scene), ("", self.assign_scene),
                                        ("", self.start_node)), self.status), "Graph")
        self.subtitle = QLineEdit()
        self.choice = QComboBox()
        self.label = QLineEdit()
        self.requires = QComboBox()
        self.choice.currentIndexChanged.connect(self.load_choice)
        self.dialogue = self.form(("Subtitle / dialogue", self.subtitle), ("Choice", self.choice),
                                  ("Choice label", self.label), ("Required flag", self.requires),
                                  ("", button("Apply dialogue", self.apply_dialogue)))
        self.addTab(self.dialogue, "Dialogue")
        self.objective = QComboBox()
        self.objective_text = QLineEdit()
        self.assignment = QComboBox()
        self.objective.currentTextChanged.connect(
            lambda key: self.objective_text.setText(str(self.table("objectives").get(key, ""))))
        self.objectives = self.form(("Edit objective", self.objective), ("Objective text", self.objective_text),
                                    ("Selected node objective", self.assignment),
                                    ("", button("Apply objectives", self.apply_objectives)))
        self.addTab(self.objectives, "Objectives")
        self.findings = QListWidget()
        self.findings.itemClicked.connect(self.reveal)
        self.addTab(self.findings, "Validation")
        self.debug = QPlainTextEdit(readOnly=True)
        self.addTab(self.debug, "Debugger")
        from .sequencer import Sequencer
        self.sequencer = Sequencer(self)
        self.addTab(self.sequencer, "Sequencer")
        self.refresh()

    @staticmethod
    def page(*widgets):
        page = QWidget()
        layout = QVBoxLayout(page)
        for widget in widgets:
            layout.addWidget(widget)
        return page

    @staticmethod
    def form(*rows):
        page = QWidget()
        layout = QFormLayout(page)
        for label, widget in rows:
            layout.addRow(label, widget)
        return page

    def table(self, key):
        value = self.data.get(key) if isinstance(self.data, dict) else None
        return value if isinstance(value, dict) else {}

    def node(self):
        node = self.table("nodes").get(self.node_id)
        return node if isinstance(node, dict) else {}

    def open(self, project):
        self.sequencer.stop()
        self.data, self.node_id, self.pending, self.path = None, None, None, None
        self.load_error = ""
        self.debug.clear()
        self.saved_data = None
        self.dirty = False
        try:
            self.path = project.resolve("story.json")
            if self.path.exists():
                self.data = read_json(self.path)
                self.saved_data = self.data
        except (OSError, ValueError) as exc:
            self.load_error = str(exc)
        self.refresh()

    def save(self):
        if self.dirty:
            _atomic_json(self.path, self.data)
            self.saved_data = self.data
            self.dirty = False

    def edit(self, label, after):
        if after != self.data:
            self.window.document.history.push(StoryEdit(self, label, after))

    def replace(self, data):
        self.data = data
        self.dirty = data != self.saved_data
        self.refresh()
        self.window.sync_controls()

    def arm(self):
        self.pending = self.node_id, self.edge.currentIndex()
        self.status.setText("Click a destination node.")

    def pick(self, node_id):
        if self.pending is not None:
            source, index = self.pending
            self.pending = None
            after = deepcopy(self.data)
            _, owner, key = edges(after["nodes"][source])[index]
            owner[key] = node_id
            self.edit("Connect story edge", after)
        else:
            self.node_id = node_id
        self.refresh()

    def reveal(self, item):
        node_id = item.data(Qt.ItemDataRole.UserRole)
        if node_id is not None:
            self.pending = None
            self.pick(node_id)
            self.setCurrentWidget(self.view.parentWidget())
            self.view.centerOn(self.cards[node_id])

    def refresh(self):
        self.pending = None
        nodes = self.table("nodes")
        if self.node_id not in nodes:
            start = self.data.get("start") if isinstance(self.data, dict) else None
            self.node_id = start if isinstance(start, str) and start in nodes else next(iter(nodes), None)
        self.validate()
        self.draw(nodes)
        node = self.node()
        self.status.setText(self.load_error or (f"Selected: {self.node_id}" if node else "Open a project with story.json."))
        self.edge.clear()
        self.edge.addItems([label for label, _, _ in edges(node)])
        self.connect_edge.setEnabled(self.edge.count() > 0)
        self.refresh_chapter()
        self.show_destination()
        self.dialogue.setEnabled(bool(node))
        self.objectives.setEnabled(bool(node))
        self.subtitle.setText(str(node.get("subtitle", "")))
        self.requires.clear()
        self.requires.addItems(["", *self.table("flags")])
        self.choice.clear()
        if node.get("kind") == "choice":
            self.choice.addItems([label for label, _, _ in edges(node)])
        self.load_choice()
        self.objective.clear()
        self.assignment.clear()
        for combo in (self.objective, self.assignment):
            combo.addItems(list(self.table("objectives")))
            combo.setCurrentText(str(node.get("objective", "")))
        self.sequencer.sync()

    def validate(self):
        self.graph = None
        self.findings.clear()
        nodes = self.table("nodes")
        for node_id, node in nodes.items():
            if not isinstance(node, dict):
                continue
            for label, owner, key in edges(node):
                target = owner.get(key)
                if not isinstance(target, str) or target not in nodes:
                    self.finding(f"{node_id} / {label}: missing target {target!r}", node_id)
        if self.data is None and not self.load_error:
            return
        try:
            if self.load_error:
                raise ValueError(self.load_error)
            self.graph = project_graph(self.window.document.project, self.data)
        except (ValueError, TypeError) as exc:
            self.finding(str(exc), next((key for key in nodes if str(exc).startswith(f"node {key} ")), None))
        else:
            for warning in self.graph.warnings:
                self.finding(warning, warning.removeprefix("unreachable node: "))
            if not self.findings.count():
                self.finding("No graph findings.")

    def chapter_for(self, node):
        chapter = node.get("chapter") if isinstance(node, dict) else None
        item = self.table("chapters").get(chapter) if isinstance(chapter, str) else None
        return item if isinstance(item, dict) else None

    def refresh_chapter(self):
        project = self.window.document.project
        chapter = self.chapter_for(self.node())
        self.chapter_scene.clear()
        if project is not None and chapter is not None:
            for item in project.scenes.values():
                self.chapter_scene.addItem(item.name, str(item.id))
            key = chapter.get("scene")
            target = story_scenes(project).get(key) if isinstance(key, str) else None
            index = self.chapter_scene.findData(str(target.id)) if target else -1
            self.chapter_scene.setCurrentIndex(index)
        self.assign_scene.setEnabled(self.chapter_scene.count() > 0)
        self.start_node.setEnabled(bool(self.node()) and self.data.get("start") != self.node_id)

    def show_destination(self):
        index = self.edge.currentIndex()
        links = edges(self.node())
        if not 0 <= index < len(links):
            self.destination.clear()
            return
        _, owner, field = links[index]
        key = owner.get(field)
        node = self.table("nodes").get(key) if isinstance(key, str) else None
        chapter = self.chapter_for(node)
        scene = chapter.get("scene") if chapter is not None else None
        project = self.window.document.project
        target = story_scenes(project).get(scene) if isinstance(scene, str) and project else None
        label = target.name if target else f"unresolved scene {scene!r}"
        self.destination.setText(f"Destination: {key} → {label}")

    def apply_chapter_scene(self):
        chapter = self.chapter_for(self.node())
        key = self.chapter_scene.currentData()
        if chapter is not None and key is not None:
            project = self.window.document.project
            current = chapter.get("scene")
            target = story_scenes(project).get(current) if isinstance(current, str) else None
            if target is not None and str(target.id) == key:
                return
            data = deepcopy(self.data)
            data["chapters"][self.node()["chapter"]]["scene"] = key
            self.edit("Set chapter scene", data)

    def apply_start(self):
        if self.node():
            self.edit("Set story start", self.data | {"start": self.node_id})

    def finding(self, message, node_id=None):
        self.findings.addItem(message)
        self.findings.item(self.findings.count() - 1).setData(Qt.ItemDataRole.UserRole, node_id)

    def draw(self, nodes):
        scene = self.view.scene()
        scene.clear()
        self.cards = {}
        for index, (key, node) in enumerate(nodes.items()):
            x, y = (index % 3) * 230, (index // 3) * 105
            card = scene.addRect(0, 0, 177, 54, QPen(QColor("#7184a0")),
                                 QBrush(QColor("#245782" if key == self.node_id else "#283749")))
            card.setPos(x, y)
            card.setData(0, key)
            card.setZValue(1)
            label = scene.addText(f"{key}\n{node.get('kind', '') if isinstance(node, dict) else 'Invalid'}")
            label.setDefaultTextColor(Qt.GlobalColor.white)
            label.setParentItem(card)
            label.setTextWidth(177)
            self.cards[key] = card
        for key, node in nodes.items():
            if not isinstance(node, dict):
                continue
            card = self.cards[key]
            for index, (label, owner, field) in enumerate(edges(node)):
                target = owner.get(field)
                destination = self.cards.get(target) if isinstance(target, str) else None
                x, y = card.x() + 177, card.y() + 14 + min(index, 8) * 4
                end_x, end_y = (destination.x(), destination.y() + 36) if destination else (x + 38, y + 12)
                pen = QPen(QColor("#6aaccb" if destination else "#ef5252"), 2)
                segments = ((x, y, x + 14, y), (x + 14, y, end_x - 8, end_y),
                            (end_x - 8, end_y, end_x, end_y), (end_x, end_y, end_x - 5, end_y - 4),
                            (end_x, end_y, end_x - 5, end_y + 4))
                for segment in segments:
                    scene.addLine(*segment, pen).setToolTip(f"{key} / {label} → {target}")
        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-12, -12, 12, 12))

    def load_choice(self):
        choices = self.node().get("choices")
        selected = choices.get(self.choice.currentText()) if isinstance(choices, dict) else None
        valid = isinstance(selected, dict)
        self.label.setEnabled(valid)
        self.requires.setEnabled(valid)
        self.label.setText(str(selected.get("label", "")) if valid else "")
        self.requires.setCurrentText(str(selected.get("requires", "")) if valid else "")

    def apply_dialogue(self):
        after = deepcopy(self.data)
        node = after["nodes"][self.node_id]
        self.optional_text(node, "subtitle", self.subtitle.text())
        key = self.choice.currentText()
        if key:
            choice = node["choices"][key]
            choice["label"] = self.label.text().strip()
            self.optional_text(choice, "requires", self.requires.currentText())
        self.edit("Edit story dialogue", after)

    @staticmethod
    def optional_text(data, key, value):
        if value.strip():
            data[key] = value.strip()
        else:
            data.pop(key, None)

    def apply_objectives(self):
        after = deepcopy(self.data)
        objective = self.objective.currentText()
        if objective:
            after["objectives"][objective] = self.objective_text.text().strip()
        after["nodes"][self.node_id]["objective"] = self.assignment.currentText()
        self.edit("Edit story objectives", after)

    def show_state(self, state):
        self.debug.setPlainText(json.dumps(state, indent=2, ensure_ascii=False))
