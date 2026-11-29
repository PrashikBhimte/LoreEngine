import json
from pathlib import Path

import pytest

from loreengine.assets.project import read_json
from loreengine.gameplay.story_mode import SCENES, load_slot
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, GraphError, Story


FIXTURES = Path(__file__).resolve().parents[2] / "examples" / "narrative"


@pytest.fixture
def graph():
    return Graph(read_json(FIXTURES / "room_story.json"), SCENES)


def arrive(graph, *, read_note=False):
    story = Story(graph)
    if read_note:
        story.event("note_read")
    for event in ("key_collected", "door_opened", "exit_entered"):
        story.event(event)
    return story


def test_objectives_conditions_and_distinct_endings(graph):
    normal = Story(graph)
    normal.event("door_opened")
    assert normal.node_id == "find_key"
    normal.event("key_collected")
    assert normal.completed == {"key"}
    assert normal.node["objective"] == "door"

    quiet, evidence = arrive(graph), arrive(graph, read_note=True)
    for story in (quiet, evidence):
        assert story.scene == "dispatch"
        assert story.completed == {"key", "door", "crossing"}
        story.advance(2.49)
        assert story.node_id == "arrival"
        story.advance(0.01)
        assert story.node_id == "response"
    assert not quiet.choose("report")
    assert quiet.choose("leave")
    assert evidence.choose("report")
    assert (quiet.node["title"], evidence.node["title"]) == ("Quiet Exit", "Report Filed")


def test_graph_references_reachability_and_serialization(graph):
    with pytest.raises(GraphError, match="find_key target.*missing_node"):
        Graph(read_json(FIXTURES / "broken_story.json"), SCENES)
    doc = json.loads(json.dumps(graph.document))
    assert Graph(doc, SCENES).revision == graph.revision
    doc["nodes"]["unused"] = doc["nodes"]["quiet_exit"]
    assert Graph(doc, SCENES).warnings == ("unreachable node: unused",)
    doc["nodes"]["response"]["choices"]["report"]["requires"] = "deleted"
    with pytest.raises(GraphError, match="choice report condition"):
        Graph(doc, SCENES)


def test_save_resume_pending_timer_and_checkpoint_recovery(graph, tmp_path):
    story = arrive(graph, read_note=True)
    slot = StorySlot(tmp_path, graph)
    room = {
        "scene": "dispatch", "position": [0, -2.1, 0.8], "yaw": 15, "pitch": -10,
        "key": True, "door": True, "exit": True, "room_light": True, "flashlight": False,
    }
    slot.write(story, room, checkpoint=True)
    story.advance(0.75)
    slot.write(story, room)
    loaded, pose = load_slot(slot)
    assert pose == room
    assert loaded.snapshot() == story.snapshot()
    loaded.advance(1.75)
    assert loaded.choose("report")

    slot.path().write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError):
        load_slot(slot)
    checkpoint, pose = load_slot(slot, checkpoint=True)
    assert checkpoint.remaining == 2.5 and pose == room
    slot.write(story, room | {"position": [100, 2, 3]})
    with pytest.raises(GraphError, match="outside"):
        load_slot(slot)
    revised = graph.document | {"objectives": graph.objectives | {"key": "Find the key"}}
    with pytest.raises(GraphError, match="incompatible"):
        StorySlot(tmp_path, Graph(revised, SCENES)).read(checkpoint=True)
