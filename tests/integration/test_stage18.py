"""Integrated V2 demo, reuse, responsiveness and release-candidate evidence."""

from pathlib import Path
from time import perf_counter, sleep
import os
import subprocess
import sys

import pytest

from loreengine.assets.codec import decode_scene
from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project, read_json
from loreengine.exporter.build import build as export_build, preflight, stage_project, WHEEL_DIR, PANDA_WHEEL
from loreengine.exporter.inventory import inventory
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.gameplay.scenes import project_graph
from loreengine.narrative.story import Story
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import ModelAsset
from tools.stage18_fixture import build
from test_export import press_windows_key, wait_for_game_log


def test_stage18_integrated_demo_and_reuse(tmp_path):
    project, reuse, imported, source = build(tmp_path / "fixture")
    project = Project.open(project.root)
    presentation = Presentation.read(project)
    assert presentation.opening_enabled and presentation.autosave == "chapter_entry"
    assert presentation.manual_slot_count == 4
    assert len(presentation.route_layouts) == 12 and len(presentation.story_layouts) == 4
    assert project.settings.version == "2.0.0"
    graph = project_graph(project, read_json(project.resolve("story.json")))
    for read_note, choice, ending in ((False, "leave", "quiet_exit"), (True, "report", "filed_report")):
        story = Story(graph)
        if read_note:
            story.event("note_read")
        for event in ("key_collected", "door_opened", "exit_entered"):
            story.event(event)
        story.advance(3)
        assert story.choose(choice) and story.node_id == ending
    imported = reuse.assets[imported.id]
    _, prefab = decode_scene(read_json(reuse.resolve(imported.path)))
    assert any(entity.parent is not None for entity in prefab.entities())
    assert any(isinstance(component, ModelAsset) for entity in prefab.entities()
               for component in prefab.components(entity.id))
    assert imported.provenance.reusable
    assert any(asset.kind == "model" and asset.provenance.reusable for asset in reuse.assets.values())
    approvals = {source.relative: source.digest}
    staged_source, staged_scripts = preflight(project.root, "story", None, approvals)
    output = tmp_path / "staged"
    output.mkdir()
    stage_project(staged_source, staged_scripts, "story", None, output)
    assert Presentation.read(Project.open(output / "game")) == presentation
    assert (output / "game" / source.relative).read_bytes() == source.path.read_bytes()

    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        game = LoadingGame(runtime, GameSource("story", root=project.root, save_dir=tmp_path / "saves",
                                               menus=True, approvals=approvals))
        start = perf_counter()
        def wait(condition):
            deadline = perf_counter() + 15
            while not condition() and perf_counter() < deadline:
                runtime._base.taskMgr.step()
                sleep(0.005)
            assert condition()
        try:
            wait(lambda: game.menus.data is not None)
            opening_seconds = perf_counter() - start
            handle = runtime.window.getWindowHandle().getIntHandle()
            start = perf_counter()
            game.menus.main()
            assert game.menus.ui.actions[0] == game.menus.new_game
            game.menus.ui.activate(0)
            wait(lambda: game.hud is not None)
            room_seconds = perf_counter() - start
            assert runtime.window.getWindowHandle().getIntHandle() == handle
            game.session.events.extend(("key_collected", "door_opened", "exit_entered"))
            start = perf_counter()
            game.hud.update(0)
            assert game.hud.pending is not None
            wait(lambda: game.hud is not None and game.hud.story.scene == "dispatch" and game.hud.pending is None)
            transition_seconds = perf_counter() - start
            assert runtime.window.getWindowHandle().getIntHandle() == handle
            print(f"Stage 18 local timings: opening={opening_seconds:.3f}s room={room_seconds:.3f}s "
                  f"transition={transition_seconds:.3f}s")
        finally:
            game.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows native export")
def test_stage18_relocated_candidate_inventory_and_launch(tmp_path):
    if not (WHEEL_DIR / PANDA_WHEEL).is_file():
        pytest.skip("pinned Panda3D wheel unavailable")
    project, _, _, approved = build(tmp_path / "fixture")
    output = export_build(project.root, tmp_path / "exports", startup="story", output_parent=True,
                          approvals={approved.relative: approved.digest}, system_vc_runtime=True)
    output = output.rename(tmp_path / "relocated candidate")
    sbom = read_json(output / "sbom.json")
    current = inventory(output)
    assert [entry for entry in current if entry["path"] != "sbom.json"] == [
        {key: value for key, value in row.items() if key != "origin"} for row in sbom["files"]]
    assert sbom["release_status"] == "test-candidate; commercial clearance pending"
    assert sbom["external_runtime"]["name"].startswith("Microsoft Visual C++")
    assert {"game/presentation.json", f"game/{approved.relative}", "licenses/asset-credits.json"} <= {
        row["path"] for row in current}
    assert (output / "WINDOWS-PREREQUISITES.txt").is_file()
    windows = Path(os.environ["SystemRoot"])
    player_data = tmp_path / "player data"
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    env.update(PATH=str(windows / "System32"), LOCALAPPDATA=str(player_data))
    log = player_data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(output / f"{project.name}.exe")], cwd=tmp_path, env=env)
    try:
        hwnd = wait_for_game_log(process, log, project.name, "Opened game opening")
        press_windows_key(hwnd, 0x0D)
        wait_for_game_log(process, log, project.name, "Opened main menu")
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
    print(f"Stage 18 relocated candidate: {output}")
