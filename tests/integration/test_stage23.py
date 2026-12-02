"""Focused reviewed script UI and custom save state check."""

from loreengine.assets.presentation import Presentation
from pathlib import Path
from dataclasses import replace
import pytest
from PySide6.QtWidgets import QApplication
from loreengine.assets.project import Project, read_json
from loreengine.assets.screen_layout import ScreenLayout
from loreengine.editor.screen_layout import starter
from loreengine.editor.presentation import PresentationDialog
from loreengine.gameplay.room import DOOR, make_room
from loreengine.gameplay.scenes import SCENES, approved_room_sources
from loreengine.gameplay.session import RoomSession
from loreengine.gameplay.story_mode import StoryWindow, load_slot, validate_room
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import ScriptBinding
from loreengine.sdk.source import read_source


def test_stage23_reviewed_ui_action_and_saved_state(tmp_path):
    scene = make_room()
    scene.add_component(DOOR, ScriptBinding("scripts/signal.py"))
    project = Project.create(tmp_path / "second-project", scene, name="Signal Room")
    project.settings = replace(project.settings, walk_speed=5.2, interaction_range=3.1, world_signs=False)
    project.save(scene)
    path = project.resolve("scripts/signal.py")
    path.parent.mkdir()
    path.write_text('''from loreengine.sdk import Behaviour

class Script(Behaviour):
    def on_start(self, context):
        self.context = context
        context.ui_on("script_1", self.record)
        context.world_label("SIGNAL", (0, 4.8, 2.9))

    def on_interact(self, context):
        context.ui_set("ui.title", "Signal terminal")
        context.ui_set("ui.body", "Record a signal before opening the door")
        context.ui_set("ui.message", str(context.state("signals", 0)))
        context.ui_show()

    def record(self):
        count = self.context.state("signals", 0) + 1
        self.context.set_state("signals", count)
        self.context.ui_set("ui.message", str(count))
        self.context.ui_show(False)
''', encoding="utf-8")
    presentation = Presentation(story_layouts=(("script", starter("script")),))
    presentation.write(project)
    app = QApplication.instance() or QApplication([])
    dialog = PresentationDialog(None, project, Presentation.read(project))
    try:
        dialog.story_selector.setCurrentIndex(dialog.story_selector.findData("script"))
        assert {item.channel for item in dialog.story_editors["script"].value().widgets} >= {
            "ui.title", "ui.body", "ui.message"}
    finally:
        dialog.close()
        app.processEvents()
    graph = Graph(read_json(Path("examples/narrative/room_story.json")), SCENES)
    slot = StorySlot(tmp_path / "saves", graph)
    with Runtime(scene, project=project, camera_controls=False, sync_video=False) as runtime:
        game = RoomSession(runtime, scripted_door=True)
        window = None
        try:
            source = read_source(project, "scripts/signal.py")
            assert game.walk_speed == 5.2 and game.interaction_range == 3.1
            with pytest.raises(ValueError, match="not approved"):
                approved_room_sources(project, {}, scenes=(scene,))
            runtime.enable_scripts(scene, approved_room_sources(project, {source.relative: source.digest}, scenes=(scene,)))
            assert runtime.scene_root.find("**/script world label")
            window = StoryWindow(game, Story(graph), slot, presentation=presentation, project=project)
            runtime.interact_script(DOOR)
            window.refresh()
            assert game.ui_screen
            assert window.story_overlays["script"].channels["ui.title"][0][0].getText() == "Signal terminal"
            window.script_action("script_1")
            assert not game.ui_screen and game.custom_state["signals"] == 1
            assert window.save()
            restored, room = load_slot(slot)
            assert room["custom_state"] == {"signals": 1}
            legacy = dict(room)
            legacy.pop("custom_state")
            validate_room(restored, legacy, authored=True)
            runtime.disable_scripts()
            assert runtime.scene_root.find("**/script world label").isEmpty()
        finally:
            if window is not None:
                window.close()
            game.close()
