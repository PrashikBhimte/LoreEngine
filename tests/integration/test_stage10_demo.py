import pytest

from loreengine.assets.project import Project, _atomic_json, read_json
from loreengine.exporter.build import preflight
from loreengine.gameplay.scenes import dispatch_id, project_graph, story_scenes
from loreengine.narrative.story import Story
from loreengine.runtime.components import Atmosphere
from tools.stage10_demo import create


def test_demo_project_reopens_and_supports_both_story_routes(tmp_path):
    directory = tmp_path / "The Last Room"
    create(directory)
    project = Project.open(directory)
    assert not project.diagnostics(project.scene)
    assert any(isinstance(value, Atmosphere) for entity in project.scene.entities()
               for value in project.scene.components(entity.id))
    graph = project_graph(project, read_json(project.resolve("story.json")))
    assert story_scenes(project)["dispatch"].id == dispatch_id(project)
    assert not graph.warnings
    assert graph.chapters["maintenance"]["title"].startswith("The Last Room")
    for read_note, choice, ending in ((False, "leave", "quiet_exit"), (True, "report", "filed_report")):
        story = Story(graph)
        if read_note:
            story.event("note_read")
        for event in ("key_collected", "door_opened", "exit_entered"):
            story.event(event)
        story = Story.restore(graph, story.snapshot())
        story.advance(3)
        assert story.choose(choice)
        assert story.node_id == ending


def test_legacy_demo_upgrade_and_missing_authored_destination(tmp_path):
    project = create(tmp_path / "room")
    story_path = project.resolve("story.json")
    data = read_json(story_path)
    revision = project_graph(project, data).revision
    path = project.resolve("project.json")
    legacy = read_json(path)
    del legacy["scene_catalog"]
    legacy["schema_version"] = 2
    _atomic_json(path, legacy)
    old = Project.open(project.root)
    assert project_graph(old, data).revision == revision and old.project_id == project.project_id
    assert old.scenes[dispatch_id(old)].name == "Dispatch"
    old.save(old.scene)
    assert Project.open(old.root).scenes[dispatch_id(old)].name == "Dispatch"

    data["chapters"]["dispatch"]["scene"] = "missing"
    _atomic_json(story_path, data)
    with pytest.raises(ValueError, match="chapter dispatch scene: unknown reference 'missing'"):
        preflight(old.root, "story", None, {})
