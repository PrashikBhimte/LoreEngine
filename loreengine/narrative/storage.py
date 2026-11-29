"""Versioned single-slot story saves and chapter checkpoints."""

from pathlib import Path

from loreengine.assets.project import _atomic_json, read_json

from .story import GraphError, Story


class StorySlot:
    def __init__(self, directory, graph):
        self.directory = Path(directory)
        self.graph = graph

    def path(self, checkpoint=False):
        return self.directory / ("checkpoint.json" if checkpoint else "story.json")

    def write(self, story, room, *, checkpoint=False):
        self.directory.mkdir(parents=True, exist_ok=True)
        _atomic_json(self.path(checkpoint), {
            "version": 1, "graph": self.graph.revision, "story": story.snapshot(), "room": room,
        })

    def read(self, *, checkpoint=False):
        data = read_json(self.path(checkpoint))
        if (not isinstance(data, dict) or type(data.get("version")) is not int
                or data["version"] != 1 or data.get("graph") != self.graph.revision):
            raise GraphError("save is incompatible with this story revision")
        return Story.restore(self.graph, data.get("story")), data.get("room")
