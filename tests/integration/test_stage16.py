"""Focused checks for Stage 16 authoring and the native story menu lifecycle."""

from dataclasses import replace
from time import monotonic, sleep

from direct.showbase.MessengerGlobal import messenger
from panda3d.core import PNMImage
import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from loreengine.assets.presentation import Presentation, SCREENS
from loreengine.assets.project import Project, Provenance, _atomic_json
from loreengine.editor.presentation import PresentationDialog
from loreengine.editor.window import EditorWindow
from loreengine.exporter.build import preflight
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.gameplay.room import DOOR, KEY, make_room, prepare_audio
from loreengine.runtime.backend import Runtime
from tools.stage15_fixture import retry_fixture
from tools.stage16_fixture import make_fixture

from test_gameplay import aim_at, walk_to


ORIGIN = Provenance("LoreEngine", "tools/stage16_fixture.py", "Fixture notice", "Redistribution allowed")


def import_art(project, root):
    return {screen: project.import_asset(root / "artwork" / f"{screen}.png", ORIGIN).id for screen in SCREENS}


def test_stage16_author_presentation_and_validate_before_export(tmp_path):
    project = make_fixture(tmp_path)
    assets = import_art(project, tmp_path)
    project.save(project.scene)
    assert Presentation.read(Project.open(project.root)) == Presentation()
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    try:
        window.projects.set_project(project)
        observed = {}

        def edit():
            dialog = app.activeModalWidget()
            if not isinstance(dialog, PresentationDialog):
                return
            try:
                dialog.opening.setChecked(True)
                dialog.autosave.setCurrentIndex(1)
                for screen, (title, copy, art) in dialog.choices.items():
                    title.setText(f"Authored {screen}")
                    copy.setPlainText(f"{screen} details")
                    art.setCurrentIndex(art.findData(str(assets[screen])))
                dialog.details["licenses"].setPlainText("Artwork and engine notices")
                dialog.notices.setPlainText("missing.txt")
                dialog.apply()
                observed["missing"] = dialog.error.text()
                dialog.notices.setPlainText("fixture-notice.txt")
                dialog.apply()
            finally:
                if dialog.isVisible():
                    dialog.reject()

        QTimer.singleShot(0, edit)
        window.projects.presentation_action.trigger()
        assert "Notice missing.txt" in observed["missing"]
        assert window.projects.dirty()
        assert not project.resolve("presentation.json").exists()
        assert window.projects.save_current()
        reopened = Project.open(project.root)
        saved = Presentation.read(reopened)
        assert saved.opening_enabled and saved.autosave == "chapter_entry"
        assert saved.menu_title == "Authored menu"
        assert saved.licenses == "Artwork and engine notices"
        assert saved.notices == ("fixture-notice.txt",)
        assert {screen: getattr(saved, f"{screen}_art") for screen in SCREENS} == assets
        preflight(project.root, "story", None, {})

        illustration = project.path(assets["loading"], "texture")
        parked = illustration.rename(illustration.with_suffix(".held"))
        try:
            with pytest.raises(ValueError, match="Loading artwork: missing texture asset"):
                preflight(project.root, "story", None, {})
            with pytest.raises(ValueError, match="Loading artwork: missing texture asset"):
                GameSource("story", root=project.root, save_dir=tmp_path).prepare_menu()
        finally:
            parked.rename(illustration)
    finally:
        window.close()
        app.processEvents()


def wait(game, predicate):
    end = monotonic() + 8
    while not predicate() and monotonic() < end:
        game.update(0)
        game.runtime._base.graphicsEngine.renderFrame()
        sleep(0.005)
    assert predicate()


def button(game, prefix):
    ui = game.menus.ui
    index = next(index for index, item in enumerate(ui.buttons) if item["text"].startswith(prefix))
    ui.activate(index)


def enter_dispatch(game):
    room = game.session
    walk_to(room, 0, -2.2)
    walk_to(room, 0, 3.9)
    aim_at(room, DOOR)
    room.interact()
    walk_to(room, 0, 6.9)
    game.update(0)
    wait(game, lambda: game.hud is not None and game.hud.story.scene == "dispatch")


def test_stage16_native_navigation_pause_save_restore_and_recovery(tmp_path):
    project = make_fixture(tmp_path)
    art = import_art(project, tmp_path)
    model, _ = retry_fixture(project, tmp_path / "models")
    presentation = Presentation(opening_enabled=True, opening_title="Opening card", menu_title="Title card",
                                loading_title="Loading card", loading_text="Entering the room.",
                                opening_art=art["opening"], menu_art=art["menu"], loading_art=art["loading"],
                                autosave="chapter_entry")
    presentation.write(project)
    audio_root = tmp_path / "audio"
    audio_root.mkdir()
    audio, cues = prepare_audio(audio_root, make_room())
    source = GameSource("story", root=project.root, save_dir=tmp_path / "saves", audio=audio, cues=cues, menus=True)
    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        window = runtime.window
        handle = window.getWindowHandle().getIntHandle()
        game = LoadingGame(runtime, source)
        try:
            wait(game, lambda: game.menus.ui.visible and game.menus.data is not None)
            slot = game.menus.data.slot
            ui = game.menus.ui
            assert [item["text"] for item in ui.buttons] == ["Continue"]
            assert ui.art.node.hasTexture()
            messenger.send("enter")
            messenger.send("tab")
            assert ui.buttons[ui.focus]["text"] == "Load"
            messenger.send("shift-tab")
            assert ui.buttons[ui.focus]["text"] == "New Game"
            messenger.send("w")
            game.update(0.25)
            assert runtime.simulation_ticks == 0 and game.session is None
            messenger.send("enter")
            assert game.title.getText() == "Loading card"
            runtime._base.graphicsEngine.renderFrame()
            rendered = PNMImage()
            assert window.getScreenshot(rendered)
            color = rendered.getXel(rendered.getXSize() // 10, rendered.getYSize() // 2)
            assert color[2] > color[0] * 1.5, color
            wait(game, lambda: game.hud is not None)
            room = game.session
            assert not slot.path(slot_id="autosave").exists()
            room._sound("key")
            messenger.send("escape")
            assert room.paused and runtime._audio._paused and game.hud.root.isHidden()
            ticks = runtime.simulation_ticks
            game.update(0.2)
            assert runtime.simulation_ticks == ticks
            button(game, "Save")
            button(game, "Slot 1")
            first = slot.path(slot_id="manual-1")
            initial = first.read_bytes()
            button(game, "Slot 1")
            assert [item["text"] for item in ui.buttons] == ["Cancel", "Overwrite"]
            messenger.send("enter")
            assert first.read_bytes() == initial
            button(game, "Back")
            button(game, "Resume")
            assert not room.paused and not runtime._audio._paused

            walk_to(room, 0, -2.2)
            walk_to(room, -2.8, -2.2)
            aim_at(room, KEY)
            room.interact()
            messenger.send("f5")
            messenger.send("escape")
            button(game, "Save")
            button(game, "Slot 2")
            second = slot.path(slot_id="manual-2")
            pose = room.snapshot()["position"]
            with pytest.raises(ValueError, match="Out of range float"):
                slot.write(game.hud.story, room.snapshot() | {"yaw": float("nan")}, slot_id="manual-1")
            assert first.read_bytes() == initial
            assert not list(first.parent.glob(".save-*"))
            button(game, "Back")
            button(game, "Resume")
            enter_dispatch(game)
            assert slot.read(slot_id="autosave")[0].node_id == "arrival"
            assert slot.read(checkpoint=True)[0].node_id == "arrival"
            messenger.send("escape")
            button(game, "Load")
            _atomic_json(slot.path(slot_id="manual-3"), {"version": 1, "graph": "older revision"})
            second.write_text("{broken", encoding="utf-8")
            button(game, "Slot 2")
            assert game.session.scene == "dispatch" and game.session.paused
            assert "Corrupt" in ui.buttons[1]["text"] and "Incompatible" in ui.buttons[2]["text"]

            parked = model.rename(model.with_suffix(".held"))
            try:
                button(game, "Autosave")
                wait(game, lambda: game.failed)
                assert runtime.world.getNumCharacters() == runtime.world.getNumRigidBodies() == 0
                assert {item["text"] for item in ui.buttons} == {"Retry", "Return to Main Menu", "Quit"}
            finally:
                parked.rename(model)
            button(game, "Retry")
            wait(game, lambda: game.hud is not None)
            assert game.hud.story.node_id == "arrival"
            messenger.send("f9")
            game.update(0)
            wait(game, lambda: game.hud is not None)
            assert game.session.snapshot()["position"] == pytest.approx(pose)
            assert game.hud.story.node_id == "unlock" and game.session.inventory == {"brass"}
            messenger.send("f8")
            game.update(0)
            wait(game, lambda: game.hud is not None)
            assert game.hud.story.node_id == "arrival"
            messenger.send("escape")
            button(game, "Return to Main Menu")
            assert game.hud is None and game.session is None and runtime.world.getNumCharacters() == 0
            assert not runtime._audio._voices and runtime._scripts is None
            button(game, "New Game")
            wait(game, lambda: game.hud is not None)
            assert game.hud.story.node_id == "find_key" and not game.session.inventory
            assert first.read_bytes() == initial
            assert runtime.window == window and window.getWindowHandle().getIntHandle() == handle
        finally:
            game.close()

        replace(presentation, opening_enabled=False, autosave="off").write(project)
        old_autosave = slot.path(slot_id="autosave").stat().st_mtime_ns
        game = LoadingGame(runtime, source)
        try:
            wait(game, lambda: game.menus.ui.visible and game.menus.data is not None)
            assert game.menus.ui.buttons[0]["text"] == "New Game"
            button(game, "Load")
            button(game, "Quick Save")
            wait(game, lambda: game.hud is not None)
            enter_dispatch(game)
            assert slot.path(slot_id="autosave").stat().st_mtime_ns == old_autosave
            assert slot.read(checkpoint=True)[0].node_id == "arrival"
        finally:
            game.close()
