"""Versioned story saves, with fixed filenames for each slot."""

from datetime import datetime
import json
from os import fstat
from pathlib import Path

from loreengine.assets.project import _atomic_json, _unique_object

from .story import GraphError, Story


MANUAL_SLOTS = ("manual-1", "manual-2", "manual-3")
LOAD_SLOTS = (*MANUAL_SLOTS, "autosave", "story", "checkpoint")
SLOT_LABELS = dict(zip(LOAD_SLOTS, ("Slot 1", "Slot 2", "Slot 3", "Autosave", "Quick Save", "Checkpoint")))
NUMBERED_SLOTS = tuple(f"manual-{number}" for number in range(1, 13))


class IncompatibleSave(GraphError):
    """The save belongs to a different format or story graph."""


class StorySlot:
    def __init__(self, directory, graph):
        self.directory = Path(directory)
        self.graph = graph

    def path(self, checkpoint=False, *, slot_id=None):
        name = self._slot_id(checkpoint, slot_id)
        return self.directory / f"{name}.json"

    @staticmethod
    def _slot_id(checkpoint, slot_id):
        name = slot_id if slot_id is not None else "checkpoint" if checkpoint else "story"
        if name not in LOAD_SLOTS and name not in NUMBERED_SLOTS:
            raise ValueError(f"Unknown save slot: {name}")
        return name

    def write(self, story, room, *, checkpoint=False, slot_id=None):
        self.directory.mkdir(parents=True, exist_ok=True)
        _atomic_json(self.path(checkpoint, slot_id=slot_id), {
            "version": 1, "graph": self.graph.revision, "story": story.snapshot(), "room": room,
        })

    def read(self, *, checkpoint=False, slot_id=None):
        data, _ = self._document(checkpoint, slot_id)
        return self._restore(data)

    def inspect(self, slot_id):
        data, modified = self._document(False, slot_id)
        story, room = self._restore(data)
        return story, room, datetime.fromtimestamp(modified)

    def _document(self, checkpoint, slot_id):
        with self.path(checkpoint, slot_id=slot_id).open(encoding="utf-8") as stream:
            data = json.load(stream, object_pairs_hook=_unique_object)
            return data, fstat(stream.fileno()).st_mtime

    def _restore(self, data):
        if not isinstance(data, dict) or type(data.get("version")) is not int or not isinstance(data.get("graph"), str):
            raise GraphError("malformed story save")
        if data["version"] != 1 or data["graph"] != self.graph.revision:
            raise IncompatibleSave("save is incompatible with this story revision")
        return Story.restore(self.graph, data.get("story")), data.get("room")
