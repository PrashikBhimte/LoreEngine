"""Verify authoring and the exported native menu through their normal entry points."""

from dataclasses import replace
import os
from pathlib import Path
import subprocess

from PySide6.QtWidgets import QApplication
import pytest

from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project, Provenance, read_json
from loreengine.editor.presentation import PresentationDialog
from loreengine.editor.screen_layout import starter
from loreengine.exporter.build import build
from tools.stage10_demo import create

from test_export import press_windows_key, wait_for_game_log


def test_stage19_canvas_saves_layout_and_validates_navigation(tmp_path):
    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "project")
    assert Presentation.read(project).menu_layout is None
    dialog = PresentationDialog(None, project, Presentation.read(project))
    try:
        editor = dialog.layouts["menu"]
        editor.enable()
        button = editor.items[2]
        button.setPos(52, 92)
        button.setSelected(True)
        editor.move(1)
        dialog.apply()
        dialog.value.write(project)
        saved = Presentation.read(Project.open(project.root)).menu_layout
        assert saved.widgets[3].action == "new_game"
        assert saved.widgets[3].x == pytest.approx(52 / 480)
        assert saved.widgets[3].y == pytest.approx(92 / 300)
        widgets = tuple(item for item in saved.widgets if item.action != "quit")
        with pytest.raises(ValueError, match="needs Quit"):
            replace(dialog.value, menu_layout=replace(saved, widgets=widgets))
    finally:
        dialog.close()
        app.processEvents()


@pytest.mark.skipif(os.name != "nt", reason="Windows native export")
def test_stage19_relocated_export_runs_authored_widget_actions(tmp_path):
    project = create(tmp_path / "project", name="Stage 19 UI")
    windows = Path(os.environ["SystemRoot"])
    font = project.import_asset(windows / "Fonts/segoeui.ttf",
                                Provenance("Microsoft", "Windows test installation", "Local fixture", "Local test only"))
    opening, menu = starter("opening"), starter("menu")
    title, body, new_game, *rest = menu.widgets
    settings = next(item for item in rest if item.action == "settings")
    menu = replace(menu, font=font.id, widgets=(
        title, body, replace(settings, text="Options First", x=0.4, y=0.22),
        replace(new_game, text="Enter the Room", x=0.05, y=0.34),
        *(item for item in rest if item != settings),
    ))
    presentation = Presentation(opening_enabled=True, opening_layout=opening, menu_layout=menu)
    presentation.write(project)
    project.save(project.scene)
    target = build(project.root, tmp_path / "exports", startup="story", output_parent=True)
    target = target.rename(tmp_path / "relocated game")
    staged = Project.open(target / "game")
    assert Presentation.read(staged) == presentation
    assert staged.assets[font.id].provenance == font.provenance
    assert f"game/{font.path}" in {entry["path"] for entry in read_json(target / "sbom.json")["files"]}
    data = tmp_path / "player data"
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    env.update(PATH=str(windows / "System32"), LOCALAPPDATA=str(data))
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(target / f"{project.name}.exe")], cwd=tmp_path, env=env)
    try:
        hwnd = wait_for_game_log(process, log, project.name, "Opened game opening")
        press_windows_key(hwnd, 0x0D)
        wait_for_game_log(process, log, project.name, "Opened main menu")
        press_windows_key(hwnd, 0x09)  # The authored order places New Game second.
        press_windows_key(hwnd, 0x0D)
        assert wait_for_game_log(process, log, project.name, "Loaded scene Maintenance") == hwnd
        press_windows_key(hwnd, 0x1B)
        press_windows_key(hwnd, 0x26)
        press_windows_key(hwnd, 0x0D)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
