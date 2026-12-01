"""Focused Stage 17 checks."""

from dataclasses import replace
from time import monotonic, sleep

import pytest
from direct.showbase.MessengerGlobal import messenger

from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project
from loreengine.assets.settings import PlayDefaults
from loreengine.exporter.build import preflight, stage_project
from loreengine.gameplay.loading import GameSource, LoadingGame
from loreengine.gameplay.preferences import PlayerPreferences
from loreengine.gameplay.room import KEY
from loreengine.runtime.backend import Runtime
from tools.stage10_demo import create
from test_gameplay import aim_at


def test_stage17_author_defaults_reach_export(tmp_path):
    project = create(tmp_path / "source")
    project.settings = replace(project.settings, max_width=1920, max_height=1080,
                               play=PlayDefaults(master=0.5, sensitivity=0.25))
    project.save(project.scene)
    presentation = Presentation(settings_title="Tune the game", settings_text="Volume and controls")
    presentation.write(project)
    source, approvals = preflight(project.root, "story", None, {})
    output = tmp_path / "output"
    output.mkdir()
    stage_project(source, approvals, "story", None, output)
    staged = Project.open(output / "game")
    assert staged.settings == project.settings
    assert Presentation.read(staged) == presentation


def test_stage17_preferences_and_conflicts(tmp_path):
    defaults = PlayDefaults(master=0.5)
    prefs = PlayerPreferences(tmp_path, defaults)
    assert prefs.play == defaults
    with pytest.raises(ValueError, match="different"):
        replace(defaults, bindings=defaults.bindings | {"interact": "w"})
    changed = replace(defaults, music=0.4, bindings=defaults.bindings | {"interact": "mouse1"})
    prefs.write(changed, display=(1280, 720, False))
    reopened = PlayerPreferences(tmp_path, defaults)
    assert reopened.play == changed
    assert reopened.display == [1280, 720, False]


def test_stage17_native_display_and_live_controls(tmp_path):
    project = create(tmp_path / "source")
    source = GameSource("story", root=project.root, save_dir=tmp_path / "saves", menus=True)
    with Runtime(None, camera_controls=False, sync_video=False) as runtime:
        window = runtime.window
        handle = window.getWindowHandle().getIntHandle()
        game = LoadingGame(runtime, source)
        def wait(predicate):
            until = monotonic() + 10
            while not predicate() and monotonic() < until:
                runtime._base.taskMgr.step()
                sleep(0.005)
            assert predicate()
        try:
            wait(lambda: game.menus.ui.visible and not game.failed)
            settings = game.menus.settings
            display = settings.display
            wait(lambda: not display.initial)
            assert display.modes and display.accepted[2]
            display.preview((*display.accepted[:2], False))
            wait(display.matches)
            display.deadline = monotonic() - 1
            wait(lambda: display.pending is None)
            assert display.accepted[2]
            assert window.getWindowHandle().getIntHandle() == handle
            game.menus.new_game()
            wait(lambda: game.hud is not None)
            game.session.set_paused(True)
            game.menus.pause()
            changed = replace(settings.prefs.play, master=0.4, sensitivity=0.3,
                              bindings=settings.prefs.play.bindings | {"forward": "i", "interact": "r"})
            settings.save(changed, settings.home)
            assert runtime.get_audio_gain("master") == 0.4
            assert game.hud.sensitivity == 0.3
            assert runtime.input.bindings["i"] == "forward"
            game.menus.resume()
            game.session.path.setPos(-2.8, -2.2, 0.85)
            aim_at(game.session, KEY)
            game.hud.refresh()
            assert game.hud.prompt.getText() == "[R]  Pick up brass key"
            assert "R Interact" in game.hud.help.getText()
            assert "F5 Save" in game.hud.help.getText()
            messenger.send("e")
            assert not game.session.inventory
            messenger.send("r")
            assert game.session.inventory == {"brass"}
        finally:
            game.close()
