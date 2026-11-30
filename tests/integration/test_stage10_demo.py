from loreengine.assets.project import Project, read_json
from loreengine.gameplay.story_mode import SCENES
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.components import Atmosphere
from tools.stage10_demo import create


def test_demo_project_reopens_and_supports_both_story_routes(tmp_path):
    directory = tmp_path / "The Last Room"
    create(directory)
    project = Project.open(directory)
    assert not project.diagnostics(project.scene)
    assert any(isinstance(value, Atmosphere) for entity in project.scene.entities()
               for value in project.scene.components(entity.id))
    graph = Graph(read_json(project.resolve("story.json")), SCENES)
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
