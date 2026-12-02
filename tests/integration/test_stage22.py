"""Focused authored story overlay check."""

from dataclasses import replace

from PySide6.QtWidgets import QApplication
import pytest

from loreengine.assets.presentation import Presentation
from loreengine.editor.presentation import PresentationDialog
from loreengine.editor.screen_layout import starter
from loreengine.gameplay.room import make_room
from loreengine.gameplay.session import RoomSession
from loreengine.gameplay.story_mode import StoryWindow
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.assets.project import read_json
from loreengine.gameplay.scenes import SCENES
from loreengine.runtime.backend import Runtime
from tools.stage10_demo import create


def test_stage22_authored_hud_choice_and_ending(tmp_path):
    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "project")
    dialog = PresentationDialog(None, project, Presentation())
    try:
        for screen in ("hud", "choice", "ending"):
            dialog.story_selector.setCurrentIndex(dialog.story_selector.findData(screen))
            dialog.story_editors[screen].enable()
        dialog.apply()
        layouts = dict(dialog.value.story_layouts)
        assert len(layouts) == 3
        hud = layouts["hud"]
        layouts["hud"] = replace(hud, widgets=tuple(item for item in hud.widgets
                                                       if item.channel != "hud.crosshair"))
        presentation = replace(dialog.value, story_layouts=tuple(layouts.items()))
        presentation.write(project)
        assert Presentation.read(project) == presentation
        with pytest.raises(ValueError, match="Invalid hud channel"):
            replace(presentation, story_layouts=(("hud", replace(
                layouts["hud"], widgets=(replace(layouts["hud"].widgets[0], channel="settings.master"),))),))
    finally:
        dialog.close()
        app.processEvents()

    graph = Graph(read_json(project.resolve("story.json")), SCENES)
    story = Story(graph)
    slot = StorySlot(tmp_path / "saves", graph)
    with Runtime(make_room(), camera_controls=False, sync_video=False) as runtime:
        room = RoomSession(runtime)
        window = StoryWindow(room, story, slot, presentation=presentation, project=project, images={})
        try:
            assert "hud.crosshair" not in window.story_overlays["hud"].channels
            assert window.story_overlays["hud"].channels["story.objective"][0][0].getText() == "Find the brass key"
            story.flags["read_note"] = True
            story._enter("response")
            window.refresh()
            assert "Report the maintenance note" in window.story_overlays["choice"].channels["story.choices"][0][0].getText()
            window.move_choice(1)
            window.activate_choice()
            assert story.node["title"] == "Report Filed"
            assert window.story_overlays["ending"].channels["story.ending.title"][0][0].getText() == "Report Filed"
        finally:
            window.close()
            room.close()
