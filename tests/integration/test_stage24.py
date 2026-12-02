"""Focused migration, staged resources and relocated UI/script parity."""

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

from PySide6.QtWidgets import QApplication
import pytest

from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project, Provenance, read_json
from loreengine.assets.screen_layout import Widget
from loreengine.assets.screen_routes import ROUTES
from loreengine.assets.story_screens import STORY_SCREENS
from loreengine.editor.presentation import PresentationDialog
from loreengine.exporter.build import build, preflight, stage_project, WHEEL_DIR, PANDA_WHEEL
from loreengine.gameplay.preferences import PlayerPreferences
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.gameplay.session import RoomSession
from loreengine.gameplay.story_mode import StoryWindow
from loreengine.gameplay.scenes import project_graph
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Story
from loreengine.sdk.source import read_source
from loreengine.runtime.backend import Runtime
from tools.stage10_demo import create
from tools.stage23_fixture import build as scripted_fixture

from test_export import press_windows_key, wait_for_game_log


def test_stage24_opt_in_migration_preserves_saves_preferences_and_assets(tmp_path):
    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "legacy")
    legacy = Presentation(opening_enabled=True, opening_title="Before", opening_text="Legacy opening",
                          menu_title="Old menu", menu_text="Keep this copy", settings_title="Options",
                          note_title="Archive", note_text="Custom log")
    legacy.write(project)
    save_dir = tmp_path / "player data"
    graph = project_graph(project, read_json(project.resolve("story.json")))
    slot = StorySlot(save_dir, graph)
    room = {"scene": "room", "position": [0, -3.7, 1.7], "yaw": 0.0, "pitch": 0.0,
            "key": False, "door": False, "exit": False, "room_light": True, "flashlight": False}
    slot.write(Story(graph), room, slot_id="manual-1")
    PlayerPreferences(save_dir, project.settings.play).write(replace(project.settings.play, music=0.35))
    dialog = PresentationDialog(None, project, Presentation.read(project))
    try:
        dialog.migrate_layouts()
        dialog.apply()
        migrated = dialog.value
        assert migrated.opening_layout and migrated.menu_layout
        assert set(dict(migrated.route_layouts)) == set(ROUTES)
        assert set(dict(migrated.story_layouts)) == set(STORY_SCREENS)
        assert migrated.opening_title == "Before" and migrated.menu_text == "Keep this copy"
        migrated.write(project)
    finally:
        dialog.close()
        app.processEvents()
    assert StorySlot(save_dir, graph).read(slot_id="manual-1")[1] == room
    assert PlayerPreferences(save_dir, project.settings.play).play.music == pytest.approx(0.35)
    reopened = Presentation.read(Project.open(project.root))
    assert reopened == migrated
    font_path = Path(os.environ["SystemRoot"]) / "Fonts/segoeui.ttf"
    font = project.import_asset(font_path, Provenance("Microsoft", "Windows fixture", "Local font", "Local test only"))
    image_path = tmp_path / "art.png"
    from panda3d.core import Filename, PNMImage
    image = PNMImage(4, 4)
    image.fill(0.2, 0.5, 0.8)
    assert image.write(Filename.fromOsSpecific(str(image_path)))
    art = project.import_asset(image_path, Provenance("Test", "Generated fixture", "CC0", "May redistribute"))
    menu = replace(migrated.menu_layout, font=font.id, widgets=(*migrated.menu_layout.widgets,
                   Widget(uuid4(), "image", "", 0.02, 0.02, 0.12, 0.12, 0.025, image=art.id)))
    modified = replace(migrated, menu_layout=menu)
    with pytest.raises(ValueError, match="needs Quit"):
        replace(modified, menu_layout=replace(menu, widgets=tuple(
            widget for widget in menu.widgets if widget.action != "quit")))
    with pytest.raises((KeyError, ValueError)):
        replace(modified, menu_layout=replace(menu, font=uuid4())).resources(project, decode_art=False)
    modified.write(project)
    project.save(project.scene)
    source, approvals = preflight(project.root, "story", None, {})
    output = tmp_path / "stage"
    output.mkdir()
    stage_project(source, approvals, "story", None, output)
    staged = Project.open(output / "game")
    assert Presentation.read(staged) == modified
    assert staged.assets[font.id].provenance == font.provenance
    assert staged.assets[art.id].provenance == art.provenance
    with Runtime(project.scene, project=project, camera_controls=False, sync_video=False) as runtime:
        game = RoomSession(runtime)
        window = StoryWindow(game, Story(graph), slot, presentation=modified, project=project, images={art.id: image})
        try:
            game.note_open = True
            window.refresh()
            note = window.story_overlays["note"]
            assert note.channels["note.title"][0][0].getText() == "Archive"
            assert note.channels["note.body"][0][0].getText() == "Custom log"
            assert window.modal.isHidden()
        finally:
            window.close()
            game.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows native export")
def test_stage24_relocated_export_runs_custom_ui_action(tmp_path):
    if not (WHEEL_DIR / PANDA_WHEEL).is_file():
        pytest.skip("pinned Panda3D wheel unavailable")
    project, path = scripted_fixture(tmp_path / "scripted")
    source = path.read_text(encoding="utf-8")
    source = source.replace("        if context.state(\"signals\", 0):\n            self.show_status()",
                            "        self.show_status()")
    source = source.replace("        self.context.open_door()", "        import logging\n"
                            "        logging.getLogger('loreengine.stage24').info('Signal action activated')")
    path.write_text(source, encoding="utf-8")
    approved = read_source(project, "scripts/signal_terminal.py")
    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        preview = LoadingGame(runtime, GameSource("story", root=project.root,
                              save_dir=tmp_path / "preview saves", menus=True,
                              approvals={approved.relative: approved.digest}))
        try:
            def wait(condition):
                deadline = monotonic() + 10
                while not condition() and monotonic() < deadline:
                    runtime._base.taskMgr.step()
                    sleep(0.005)
                assert condition()
            wait(lambda: preview.menus.data is not None)
            preview.menus.new_game()
            wait(lambda: preview.hud is not None)
            assert preview.session.ui_screen
            preview.hud.choose(0)
            assert preview.session.custom_state["signals"] == 1
        finally:
            preview.close()
    target = build(project.root, tmp_path / "exports", startup="story", output_parent=True,
                   approvals={approved.relative: approved.digest})
    target = target.rename(tmp_path / "relocated game")
    staged = Project.open(target / "game")
    assert Presentation.read(staged) == Presentation.read(project)
    assert read_source(staged, approved.relative).digest == approved.digest
    assert f"game/{approved.relative}" in {row["path"] for row in read_json(target / "sbom.json")["files"]}
    windows = Path(os.environ["SystemRoot"])
    data = tmp_path / "player data"
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    env.update(PATH=str(windows / "System32"), LOCALAPPDATA=str(data))
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(target / f"{project.name}.exe")], cwd=tmp_path, env=env)
    try:
        hwnd = wait_for_game_log(process, log, project.name, "Opened main menu")
        press_windows_key(hwnd, 0x0D)
        wait_for_game_log(process, log, project.name, "Loaded scene Maintenance")
        press_windows_key(hwnd, 0x31)
        wait_for_game_log(process, log, project.name, "Signal action activated")
        press_windows_key(hwnd, 0x1B)
        press_windows_key(hwnd, 0x26)
        press_windows_key(hwnd, 0x0D)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
