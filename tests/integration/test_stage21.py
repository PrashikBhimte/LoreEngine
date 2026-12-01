"""Focused checks for authored game routes and live bindings."""

from dataclasses import replace
from time import monotonic, sleep

from direct.gui.DirectGui import DirectButton, DirectOptionMenu
from PySide6.QtWidgets import QApplication
import pytest

from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project
from loreengine.assets.screen_routes import ROUTES
from loreengine.editor.presentation import PresentationDialog
from loreengine.editor.screen_layout import starter
from loreengine.exporter.build import preflight, stage_project
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.narrative.story import Story
from loreengine.runtime.backend import Runtime
from tools.stage10_demo import create
from tools.stage15_fixture import retry_fixture


def test_stage21_route_editor_validates_and_stages_authored_templates(tmp_path):
    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "project")
    dialog = PresentationDialog(None, project, Presentation())
    try:
        for route in ROUTES:
            dialog.route_selector.setCurrentIndex(dialog.route_selector.findData(route))
            dialog.route_editors[route].enable()
        dialog.manual_slots.setValue(6)
        dialog.slot_labels.setPlainText("First Journey\nSecond Journey")
        dialog.apply()
        assert dialog.value.manual_slot_count == 6
        assert len(dialog.value.route_layouts) == len(ROUTES)
        dialog.value.write(project)
        source, approvals = preflight(project.root, "story", None, {})
        output = tmp_path / "output"
        output.mkdir()
        stage_project(source, approvals, "story", None, output)
        staged = Presentation.read(Project.open(output / "game"))
        assert staged == dialog.value
        confirm = dict(staged.route_layouts)["display_confirm"]
        with pytest.raises(ValueError, match="needs these actions: revert"):
            replace(staged, route_layouts=(("display_confirm", replace(
                confirm, widgets=tuple(item for item in confirm.widgets if item.action != "revert"))),))
    finally:
        dialog.close()
        app.processEvents()


def test_stage21_native_settings_save_loading_and_recovery(tmp_path):
    project = create(tmp_path / "project")
    model, _ = retry_fixture(project, tmp_path / "fixtures")
    routes = ("settings", "display_confirm", "pause", "loading", "load_error", "save", "load", "overwrite")
    Presentation(route_layouts=tuple((route, starter(route)) for route in routes),
                 manual_slot_count=2, manual_slot_labels=("Journey",)).write(project)
    saves = tmp_path / "saves"
    source = GameSource("story", root=project.root, save_dir=saves, menus=True)
    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        game = LoadingGame(runtime, source)
        ui = game.menus.ui
        def wait(condition):
            deadline = monotonic() + 8
            while not condition() and monotonic() < deadline:
                runtime._base.taskMgr.step()
                sleep(0.005)
            assert condition()
        def click(prefix):
            index = next(index for index, button in enumerate(ui.buttons)
                         if isinstance(button, DirectButton) and (button["text"] == prefix
                             if prefix == "Back" else button["text"].startswith(prefix)))
            ui.activate(index)
        try:
            wait(lambda: game.menus.data is not None and not game.menus.settings.display.initial)
            menus = game.menus
            click("Settings")
            ui.adjust(-1)
            wait(lambda: runtime.get_audio_gain("master") < 1)
            assert runtime.get_audio_gain("master") == pytest.approx(0.95)
            wait(lambda: menus.settings.pending_play is None)
            assert menus.settings.prefs.play.master == pytest.approx(0.95)
            mode = menus.settings.display.accepted
            dropdown = next(button for button in ui.buttons if isinstance(button, DirectOptionMenu))
            if len(dropdown["items"]) > 1:
                selected = (dropdown.selectedIndex + 1) % len(dropdown["items"])
                dropdown.set(selected)
                assert menus.settings.display.pending is None
                wait(lambda: menus.settings.display.pending is not None)
                assert menus.settings.display.pending[:2] == menus.settings.display.available[selected]
                menus.settings.display.revert()
            click("Fullscreen")
            wait(lambda: menus.settings.display.pending is not None)
            assert ui.widgets.values["display.seconds"].endswith(" s")
            menus.settings.display.deadline = monotonic() - 1
            wait(lambda: menus.settings.display.pending is None)
            assert menus.settings.display.accepted == mode
            click("Back")
            click("New Game")
            assert game.authored_loading
            assert ui.widgets.values["loading.progress"] == 0
            wait(lambda: game.hud is not None)
            game.session.set_paused(True)
            menus.pause()
            click("Save Screen")
            click("Journey")
            slot = game.hud.slot
            assert slot.path(slot_id="manual-1").is_file()
            click("Journey")
            click("Cancel")
            story = Story(slot.graph)
            for event in ("key_collected", "door_opened", "exit_entered"):
                story.event(event)
            room = game.session.snapshot() | {"scene": "dispatch", "position": [0, -2.1, 0.8]}
            slot.write(story, room, slot_id="manual-3")
            click("Back")
            click("Load")
            assert any(button["text"].startswith("Slot 3") for button in ui.buttons)
            parked = model.rename(model.with_suffix(".held"))
            try:
                click("Slot 3")
                wait(lambda: game.failed)
                assert any(button["text"].startswith("Retry") for button in ui.buttons)
            finally:
                parked.rename(model)
            click("Retry")
            wait(lambda: game.hud is not None)
            assert game.hud.story.scene == "dispatch"
        finally:
            game.close()
