"""Declarative story graphs and deterministic session state."""

from hashlib import sha256
import json
from math import isfinite

from .cinematic import Track


class GraphError(ValueError):
    pass


def _table(value, name):
    if not isinstance(value, dict) or any(not isinstance(key, str) or not key for key in value):
        raise GraphError(f"{name} must be an object with nonempty IDs")
    return value


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise GraphError(f"{name} must be nonempty text")


class Graph:
    def __init__(self, document, scenes):
        # Own a JSON copy so callers cannot change the validated graph.
        self.document = json.loads(json.dumps(document, allow_nan=False))
        doc = _table(self.document, "story")
        if type(doc.get("version")) is not int or doc["version"] != 1:
            raise GraphError("unsupported story version")
        self.flags = _table(doc.get("flags"), "flags")
        if any(type(value) is not bool for value in self.flags.values()):
            raise GraphError("flag defaults must be boolean")
        self.objectives = _table(doc.get("objectives"), "objectives")
        for key, value in self.objectives.items():
            _text(value, f"objective {key}")
        self.chapters = _table(doc.get("chapters"), "chapters")
        for key, chapter in self.chapters.items():
            chapter = _table(chapter, f"chapter {key}")
            _text(chapter.get("title"), f"chapter {key} title")
            self._reference(scenes, chapter.get("scene"), f"chapter {key} scene")
        self.nodes = _table(doc.get("nodes"), "nodes")
        self.sequences = {}
        for name, sequence in _table(doc.get("sequences", {}), "sequences").items():
            try:
                self.sequences[name] = Track.parse(sequence)
            except ValueError as exc:
                raise GraphError(f"sequence {name}: {exc}") from exc
        self.start = doc.get("start")
        self._reference(self.nodes, self.start, "start node")
        self.event_flags = _table(doc.get("event_flags", {}), "event flags")
        for event, flag in self.event_flags.items():
            self._reference(self.flags, flag, f"event {event} flag")
        edges = {name: self._validate_node(name, node) for name, node in self.nodes.items()}
        visited, pending = set(), [self.start]
        while pending:
            name = pending.pop()
            if name not in visited:
                visited.add(name)
                pending.extend(edges[name])
        self.warnings = tuple(f"unreachable node: {name}" for name in sorted(self.nodes.keys() - visited))
        raw = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.revision = sha256(raw).hexdigest()

    @staticmethod
    def _reference(table, key, context):
        if not isinstance(key, str) or key not in table:
            raise GraphError(f"{context}: unknown reference {key!r}")

    def _validate_node(self, name, node):
        node = _table(node, f"node {name}")
        self._reference(self.chapters, node.get("chapter"), f"node {name} chapter")
        self._reference(self.objectives, node.get("objective"), f"node {name} objective")
        if "subtitle" in node:
            _text(node["subtitle"], f"node {name} subtitle")
        if "sequence" in node:
            self._reference(self.sequences, node["sequence"], f"node {name} sequence")
        kind = node.get("kind")
        if kind == "event":
            events = _table(node.get("events"), f"node {name} events")
            if not events:
                raise GraphError(f"node {name} needs an event")
            targets = list(events.values())
        elif kind == "delay":
            delay = node.get("seconds")
            if type(delay) not in (int, float) or not 1 / 120 <= delay <= 86400:
                raise GraphError(f"node {name} delay must be between one simulation tick and 86400 seconds")
            targets = [node.get("next")]
        elif kind == "choice":
            choices = _table(node.get("choices"), f"node {name} choices")
            if not 1 <= len(choices) <= 9:
                raise GraphError(f"node {name} needs one to nine choices")
            targets = []
            for key, choice in choices.items():
                choice = _table(choice, f"choice {key}")
                _text(choice.get("label"), f"choice {key} label")
                if "requires" in choice:
                    self._reference(self.flags, choice["requires"], f"choice {key} condition")
                targets.append(choice.get("next"))
        elif kind == "ending":
            _text(node.get("title"), f"node {name} ending title")
            targets = []
        else:
            raise GraphError(f"node {name}: unknown kind {kind!r}")
        for target in targets:
            self._reference(self.nodes, target, f"node {name} target")
        return targets


class Story:
    def __init__(self, graph):
        self.graph = graph
        self.flags = dict(graph.flags)
        self.completed = set()
        self._enter(graph.start)

    @property
    def node(self):
        return self.graph.nodes[self.node_id]

    @property
    def chapter(self):
        return self.node["chapter"]

    @property
    def scene(self):
        return self.graph.chapters[self.chapter]["scene"]

    def _enter(self, node_id):
        self.entry = getattr(self, "entry", 0) + 1
        if hasattr(self, "node_id") and self.node["objective"] != self.graph.nodes[node_id]["objective"]:
            self.completed.add(self.node["objective"])
        self.node_id = node_id
        self.remaining = self.node.get("seconds") if self.node["kind"] == "delay" else None

    def event(self, name):
        flag = self.graph.event_flags.get(name)
        if flag is not None:
            self.flags[flag] = True
        if self.node["kind"] == "event" and name in self.node["events"]:
            self._enter(self.node["events"][name])

    def advance(self, elapsed, *, stop_at_scene_change=False, stop_at_chapter_change=False):
        if not isfinite(elapsed) or elapsed < 0:
            raise ValueError("invalid story step")
        scene, chapter = self.scene, self.chapter
        while self.remaining is not None:
            if elapsed + 1e-12 < self.remaining:
                self.remaining -= elapsed
                return
            elapsed = max(0, elapsed - self.remaining)
            self._enter(self.node["next"])
            if ("sequence" in self.node or (stop_at_scene_change and self.scene != scene)
                    or (stop_at_chapter_change and self.chapter != chapter)):
                return

    def choices(self):
        if self.node["kind"] != "choice":
            return ()
        return tuple((key, choice["label"]) for key, choice in sorted(self.node["choices"].items())
                     if "requires" not in choice or self.flags[choice["requires"]])

    def choose(self, key):
        if key not in dict(self.choices()):
            return False
        self._enter(self.node["choices"][key]["next"])
        return True

    def snapshot(self):
        return {"node": self.node_id, "flags": dict(self.flags),
                "completed": sorted(self.completed), "remaining": self.remaining}

    @classmethod
    def restore(cls, graph, data):
        data = _table(data, "story state")
        node = data.get("node")
        graph._reference(graph.nodes, node, "saved node")
        flags = _table(data.get("flags"), "saved flags")
        completed = data.get("completed")
        if flags.keys() != graph.flags.keys() or any(type(value) is not bool for value in flags.values()):
            raise GraphError("invalid saved flags")
        if not isinstance(completed, list):
            raise GraphError("invalid completed objectives")
        for key in completed:
            graph._reference(graph.objectives, key, "completed objective")
        remaining = data.get("remaining")
        story = cls(graph)
        story.node_id = node
        limit = story.node.get("seconds") if story.node["kind"] == "delay" else None
        if limit is None and remaining is not None or limit is not None and (
            type(remaining) not in (int, float) or not 0 < remaining <= limit
        ):
            raise GraphError("invalid saved timer")
        story.flags, story.completed, story.remaining = dict(flags), set(completed), remaining
        return story
