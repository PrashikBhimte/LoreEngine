from math import atan2, degrees, hypot
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep
import wave

import pytest
from direct.showbase.MessengerGlobal import messenger
from panda3d.core import PNMImage, WindowProperties

from loreengine.assets.project import read_json
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.gameplay.room import DOOR, KEY, NOTE, SWITCH, make_room, prepare_audio
from loreengine.gameplay.__main__ import approved_room_sources
from loreengine.gameplay.scenes import dispatch_id
from loreengine.gameplay.session import RoomSession
from loreengine.gameplay.story_mode import SCENES, StoryWindow, load_slot
from loreengine.gameplay.window import GameWindow
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import FIXED_STEP, Runtime
from loreengine.runtime.components import ScriptBinding
from loreengine.runtime.scene import Transform
from loreengine.assets.project import Project
from loreengine.sdk.source import read_source
from tools.stage10_demo import create as create_last_room
from tools.stage15_fixture import retry_fixture


@pytest.fixture
def game():
    with Runtime(make_room(), window=False, camera_controls=False) as runtime:
        session = RoomSession(runtime)
        try:
            advance(session, 1.0)
            yield session
        finally:
            session.close()


def advance(game, seconds):
    for _ in range(round(seconds / FIXED_STEP)):
        game.update(FIXED_STEP)


def walk_to(game, x, y):
    game.runtime.input.press("w")
    try:
        for _ in range(480):
            position = game.path.getPos()
            dx, dy = x - position.x, y - position.y
            if hypot(dx, dy) < 0.09:
                return
            game.look(degrees(atan2(-dx, dy)), 0)
            game.update(FIXED_STEP)
    finally:
        game.runtime.input.release("w")
    pytest.fail(f"Could not reach {(x, y)} from {game.path.getPos()}")


def aim_at(game, entity_id):
    origin = game.aim.getPos(game.runtime.scene_root)
    x, y, z = game.runtime.position(entity_id)
    dx, dy = x - origin.x, y - origin.y
    game.look(degrees(atan2(-dx, dy)), degrees(atan2(z - origin.z, hypot(dx, dy))))


def test_character_hits_wall_and_pause_stops_time(game):
    assert game.path.getZ() == pytest.approx(0.78, abs=0.04)
    game.look(90, 0)
    game.runtime.input.press("w")
    advance(game, 2)
    assert -4.65 < game.path.getX() < -4.3
    x = game.path.getX()
    game.notify("Pending")
    game.escape()
    timer = game.message_time
    advance(game, 1)
    assert game.path.getX() == x
    assert game.message_time == timer
    assert not game.runtime.input.active("forward")
    game.escape()
    advance(game, 0.25)
    assert game.message_time < timer
    game.lose_focus()
    assert game.paused


def test_native_key_door_scenario_and_exit_trigger(game):
    aim_at(game, DOOR)
    assert game.target() is None
    walk_to(game, 0, 3.9)
    aim_at(game, DOOR)
    assert game.target() == "door"
    game.interact()
    assert not game.door_open
    assert "Locked" in game.message
    game.runtime.input.press("w")
    advance(game, 0.75)
    game.runtime.input.release("w")
    assert game.path.getY() < 4.65
    assert not game.exit_reached

    walk_to(game, 0, -2.2)
    walk_to(game, -2.8, -2.2)
    aim_at(game, KEY)
    assert game.target() == "key"
    game.interact()
    game.interact()
    assert game.target() != "key"
    assert game.inventory == {"brass"}
    assert game.events == ["key_collected"]

    walk_to(game, 0, -2.2)
    walk_to(game, 0, 3.9)
    aim_at(game, DOOR)
    game.interact()
    assert game.door_open
    walk_to(game, 0, 6.9)
    assert game.exit_reached
    assert game.events == ["key_collected", "door_opened", "exit_entered"]


def test_nearest_solid_occludes_target_and_note_closes_without_pausing(game):
    walk_to(game, -2.8, 0.7)
    aim_at(game, KEY)
    # Aim low enough that the pedestal is closer than the key.
    game.look(game.yaw, -22)
    assert game.target() is None
    game.interact()
    assert not game.inventory
    walk_to(game, 0, 0.4)
    walk_to(game, 2.55, -0.9)
    aim_at(game, NOTE)
    assert game.target() == "note"
    game.interact()
    assert game.note_open
    before = tuple(game.path.getPos())
    game.runtime.input.press("w")
    advance(game, 0.5)
    assert tuple(game.path.getPos()) == before
    game.escape()
    assert not game.note_open and not game.paused


def test_switch_and_flashlight_change_native_scene_lighting(game):
    walk_to(game, 0, 3.1)
    walk_to(game, 3.6, 3.1)
    aim_at(game, SWITCH)
    assert game.target() == "switch"
    game.interact()
    assert not game.room_light_on
    assert not game.runtime.scene_root.hasLight(game.room_light)
    game.toggle_flashlight()
    assert game.runtime.scene_root.hasLight(game.flashlight)
    game.toggle_flashlight()
    assert not game.runtime.scene_root.hasLight(game.flashlight)
    game.interact()
    assert game.runtime.scene_root.hasLight(game.room_light)


def test_cues_are_valid_imported_project_wavs(tmp_path):
    project, cues = prepare_audio(tmp_path, make_room())
    assert set(cues) == {"key", "door", "switch"}
    for asset_id in cues.values():
        path = project.path(asset_id, "audio")
        with wave.open(str(path), "rb") as audio:
            assert audio.getframerate() == 16000
            assert audio.getnframes() == 4000
            assert any(audio.readframes(4000))


def test_native_window_hud_and_pause_update():
    with Runtime(make_room(), camera_controls=False, sync_video=False) as runtime:
        game = RoomSession(runtime)
        hud = GameWindow(game)
        try:
            advance(game, 1)
            hud.refresh()
            assert hud.inventory.getText() == "Find the brass key"
            runtime.window.getGsg().getEngine().renderFrame()
            image = PNMImage()
            assert runtime.window.getScreenshot(image)
            colors = {
                tuple(image.getXel(x, y))
                for x in range(0, image.getXSize(), 24)
                for y in range(0, image.getYSize(), 24)
            }
            assert len(colors) > 4
            walk_to(game, 0, 3.55)
            game.look(0, 0)
            hud.refresh()
            engine = runtime.window.getGsg().getEngine()
            engine.renderFrame()
            assert runtime.window.getScreenshot(image)
            point = (image.getXSize() // 2 + 30, image.getYSize() // 2 - 30)
            unlit = sum(image.getXel(*point))
            game.toggle_flashlight()
            engine.renderFrame()
            assert runtime.window.getScreenshot(image)
            assert sum(image.getXel(*point)) > unlit + 0.15
            messenger.send("escape")
            hud.refresh()
            assert hud.modal_title.getText() == "Paused"
            assert not hud.modal.isHidden()
            assert hud.crosshair.isHidden()
            messenger.send("escape")
            hud.refresh()
            assert hud.modal.isHidden()
        finally:
            hud.close()
            game.close()


@pytest.mark.parametrize("surface", ["wall", "door"])
def test_first_person_camera_renders_solid_at_contact_distance(surface):
    with Runtime(make_room(), camera_controls=False, sync_video=False) as runtime:
        game = RoomSession(runtime)
        try:
            advance(game, 1)
            game.look(90 if surface == "wall" else 0, 0)
            runtime.input.press("w")
            advance(game, 3)
            runtime.input.release("w")
            if surface == "wall":
                assert -4.65 < game.path.getX() < -4.3
            else:
                assert 4.4 < game.path.getY() < 4.65
            engine = runtime.window.getGsg().getEngine()
            image = PNMImage()
            engine.renderFrame()
            assert runtime.window.getScreenshot(image)
            center = image.getXSize() // 2, image.getYSize() // 2
            visible_surface = tuple(image.getXel(*center))
            lens = game.camera.node().getLens()
            assert lens.getNear() == pytest.approx(0.05)
            # Reproduce the former clipping against the same native scene.
            lens.setNear(1.0)
            engine.renderFrame()
            assert runtime.window.getScreenshot(image)
            clipped_surface = tuple(image.getXel(*center))
            assert sum(abs(a - b) for a, b in zip(visible_surface, clipped_surface)) > 0.13
        finally:
            game.close()


@pytest.mark.parametrize("read_note, ending", [(False, "Quiet Exit"), (True, "Report Filed")])
def test_story_window_consumes_native_events_and_resumes_in_new_scene(tmp_path, read_note, ending):
    graph_path = Path(__file__).resolve().parents[2] / "examples/narrative/room_story.json"
    graph = Graph(read_json(graph_path), SCENES)
    slot = StorySlot(tmp_path, graph)
    with Runtime(make_room(), camera_controls=False, sync_video=False) as runtime:
        room = RoomSession(runtime)
        hud = StoryWindow(room, Story(graph), slot)
        try:
            advance(room, 1)
            if read_note:
                walk_to(room, 2.55, -0.9)
                aim_at(room, NOTE)
                room.interact()
                assert room.note_open
                room.escape()
            walk_to(room, 0, -2.2)
            walk_to(room, -2.8, -2.2)
            aim_at(room, KEY)
            room.interact()
            hud.update(FIXED_STEP)
            assert hud.story.node["objective"] == "door"
            walk_to(room, 0, -2.2)
            walk_to(room, 0, 3.9)
            aim_at(room, DOOR)
            room.interact()
            walk_to(room, 0, 6.9)
            hud.update(FIXED_STEP)
            story, state, checkpoint = hud.pending
            assert story.scene == "dispatch" and checkpoint
        finally:
            hud.close()
            room.close()

    with Runtime(SCENES["dispatch"](), camera_controls=False, sync_video=False) as runtime:
        room = RoomSession(runtime, scene="dispatch", saved=state)
        hud = StoryWindow(room, story, slot)
        try:
            hud.save(checkpoint=True)
            assert hud.subtitle.getText().startswith("Dispatch:")
            room.escape()
            hud.update(0.1)
            assert story.remaining == 2.5
            room.escape()
            for _ in range(27):
                hud.update(0.1)
            assert story.node_id == "response"
            assert ("Report the maintenance note" in hud.modal_text.getText()) == read_note
            hud.save()
            restored, room_state = load_slot(slot)
            assert restored.node_id == "response" and room_state["key"] and room_state["door"]
            hud.choose(int(read_note))
            assert hud.modal_title.getText() == ending
            hud.load(checkpoint=True)
            assert hud.pending[0].remaining == 2.5
        finally:
            hud.close()
            room.close()


@pytest.mark.parametrize("read_note, ending", [(False, "Quiet Exit"), (True, "Report Filed")])
def test_authored_transition_retries_in_same_native_window(tmp_path, read_note, ending):
    project = create_last_room(tmp_path / "room")
    model, pyramid = retry_fixture(project, tmp_path / "fixtures")
    audio_dir = tmp_path / "audio"
    audio_dir.mkdir()
    audio, cues = prepare_audio(audio_dir, make_room())
    source = GameSource("story", root=project.root, save_dir=tmp_path / "saves", audio=audio, cues=cues)
    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        window = runtime.window
        handle = window.getWindowHandle().getIntHandle()
        game = LoadingGame(runtime, source)
        try:
            assert not game.overlay.isHidden()

            def finish_loading():
                deadline = monotonic() + 8
                while not game.overlay.isHidden() and not game.failed and monotonic() < deadline:
                    game.update(0)
                    runtime._base.graphicsEngine.renderFrame()
                    sleep(0.003)
                assert game.overlay.isHidden() or game.failed
                assert runtime.window == window and window.getWindowHandle().getIntHandle() == handle

            finish_loading()
            assert game.hud.story.node_id == "find_key"
            messenger.send("f9")
            assert game.hud.pending is None
            assert game.hud.notice == "No manual save yet. Press F5 to save."
            first_scene, room = runtime.scene_root, game.session
            advance(room, 1)
            if read_note:
                walk_to(room, 2.55, -0.9)
                aim_at(room, NOTE)
                room.interact()
                room.escape()
            walk_to(room, 0, -2.2)
            walk_to(room, -2.8, -2.2)
            aim_at(room, KEY)
            room.interact()
            if read_note:
                room.escape()
                game.hud._foreground = True
                game.hud.refresh()
                assert "S Save story" in game.hud.modal_text.getText()
                messenger.send("s")
                room.escape()
            else:
                messenger.send("f5")
            assert game.hud.notice == "Story saved"
            saved_story, saved_room = load_slot(game.hud.slot, authored=True)
            assert saved_story.node_id == "unlock" and saved_room["key"]
            walk_to(room, 0, -2.2)
            walk_to(room, 0, 3.9)
            aim_at(room, DOOR)
            room.interact()
            parked = model.rename(model.with_suffix(".held"))
            walk_to(room, 0, 6.9)
            assert runtime._audio._voices
            game.update(0)
            finish_loading()
            assert game.failed and "missing model asset" in game.status.getText()
            assert game.controls.getText() == "R Retry    Q Quit"
            assert runtime.world.getNumRigidBodies() == runtime.world.getNumCharacters() == runtime.world.getNumGhosts() == 0
            assert first_scene.getParent().isEmpty() and not runtime._audio._voices and runtime._scripts is None
            assert not (source.save_dir / "checkpoint.json").exists()
            properties = WindowProperties()
            properties.setSize(850, 560)
            window.requestProperties(properties)
            deadline = monotonic() + 3
            while window.getXSize() != 850 and monotonic() < deadline:
                runtime._base.taskMgr.step()
            assert (window.getXSize(), window.getYSize()) == (850, 560)

            parked.rename(model)
            messenger.send("r")
            finish_loading()
            assert not game.failed and game.hud.story.node_id == "arrival"
            assert "brass" in game.session.inventory and game.session.door_open
            dispatch = project.scenes[dispatch_id(project)].scene
            assert runtime.position(pyramid) == pytest.approx(dispatch.component(pyramid, Transform).position)
            assert runtime.entity_node(pyramid).find("**/+GeomNode")
            checkpoint, state = load_slot(game.hud.slot, checkpoint=True, authored=True)
            assert checkpoint.remaining == 2.5 and state["position"] == pytest.approx((0, -2.1, 0.8))
            for _ in range(30):
                game.update(0.1)
            game.hud.choose(int(read_note))
            assert game.hud.modal_title.getText() == ending
            messenger.send("f9")
            game.update(0)
            finish_loading()
            assert game.hud.story.node_id == "unlock" and game.session.scene == "room"
            assert game.session.path.getX() == pytest.approx(-2.8, abs=0.1)
            messenger.send("f8")
            game.update(0)
            finish_loading()
            assert game.hud.story.node_id == "arrival" and game.session.scene == "dispatch"
        finally:
            game.close()


def test_broken_story_cli_names_missing_reference():
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, "-m", "loreengine.gameplay", "--story", "examples/narrative/broken_story.json"],
        cwd=root, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 2
    assert "node find_key target: unknown reference 'missing_node'" in result.stderr


def test_approved_room_script_controls_native_door_without_provider(tmp_path):
    scene = make_room()
    relative = "scripts/door.py"
    scene.add_component(DOOR, ScriptBinding(relative))
    project = Project.create(tmp_path / "room", scene)
    path = project.resolve(relative)
    path.parent.mkdir()
    path.write_text(
        'from loreengine.sdk import Behaviour\n\n'
        'class Script(Behaviour):\n'
        '    def on_interact(self, context):\n'
        '        if context.has_item("brass"):\n'
        '            context.open_door()\n'
        '        else:\n'
        '            context.notify("Script says locked")\n', encoding="utf-8",
    )
    with pytest.raises(ValueError, match="not approved"):
        approved_room_sources(project, {})
    required = read_source(project, relative)
    prepared = approved_room_sources(project, {relative: required.digest})
    with Runtime(scene, project=project, window=False, camera_controls=False) as runtime:
        game = RoomSession(runtime, scripted_door=True)
        try:
            runtime.enable_scripts(scene, prepared)
            advance(game, 1)
            walk_to(game, 0, 3.9)
            aim_at(game, DOOR)
            game.interact()
            assert game.message == "Script says locked" and not game.door_open
            walk_to(game, 0, -2.2)
            walk_to(game, -2.8, -2.2)
            aim_at(game, KEY)
            game.interact()
            walk_to(game, 0, -2.2)
            walk_to(game, 0, 3.9)
            aim_at(game, DOOR)
            game.interact()
            assert game.door_open
            walk_to(game, 0, 6.9)
            assert game.exit_reached
        finally:
            runtime.disable_scripts()
            game.close()
