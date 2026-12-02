"""Stage 27 directional shadow controls preserve legacy rendering."""

from dataclasses import replace
import os
import subprocess
import sys
from time import monotonic, sleep

import pytest
from panda3d.core import PNMImage

from loreengine.assets.project import Project
from loreengine.assets.settings import ProjectSettings
from loreengine.exporter.build import build
from loreengine.gameplay.room import make_room
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import Atmosphere, DirectionalLight, ReflectionProbe
from loreengine.runtime.scene import Transform
from tools.stage27_fixture import create as create_lit_project


def shadow_scene():
    scene = make_room()
    entity = scene.create("Window light")
    scene.set_transform(entity.id, Transform(position=(0, -2, 6)))
    scene.add_component(entity.id, DirectionalLight((0.65, 0.72, 0.85, 1)))
    return scene, entity.id


@pytest.mark.parametrize("quality,size", [("off", 0), ("low", 512), ("high", 1024)])
def test_pbr_directional_shadow_quality(tmp_path, quality, size):
    scene, light_id = shadow_scene()
    project = Project.create(tmp_path / "project", scene,
                             settings=ProjectSettings(render_pipeline="pbr", shadow_quality=quality))
    with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        light = runtime.entity_node(light_id).find("**/+DirectionalLight").node()
        assert light.isShadowCaster() is (size > 0)
        if size:
            assert light.getShadowBufferSize().x == size
        runtime.render_texture()
    assert Project.open(project.root).settings.shadow_quality == quality


def test_legacy_project_keeps_unshadowed_lights(tmp_path):
    scene, light_id = shadow_scene()
    project = Project.create(tmp_path / "project", scene)
    project.settings = replace(project.settings, shadow_quality="high")
    with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        light = runtime.entity_node(light_id).find("**/+DirectionalLight").node()
        assert not light.isShadowCaster()
        assert runtime._pbr is None


def test_shadow_quality_rejects_unknown_value():
    with pytest.raises(ValueError, match="Shadow quality"):
        ProjectSettings(shadow_quality="ultra")


def test_pbr_atmosphere_enables_shader_fog(tmp_path):
    scene, _ = shadow_scene()
    atmosphere = scene.create("Mist")
    scene.add_component(atmosphere.id, Atmosphere((0.2, 0.25, 0.3), 0.055, 1))
    project = Project.create(tmp_path / "project", scene,
                             settings=ProjectSettings(render_pipeline="pbr"))
    with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        assert runtime._pbr.enable_fog
        runtime.render_texture()


def test_static_reflection_probe_roundtrips_and_renders(tmp_path):
    scene, _ = shadow_scene()
    entity = scene.create("Room reflection")
    scene.add_component(entity.id, ReflectionProbe((0.12, 0.14, 0.18), 0.75))
    project = Project.create(tmp_path / "project", scene,
                             settings=ProjectSettings(render_pipeline="pbr"))
    with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        assert runtime._pbr.env_map is not None
        assert runtime._pbr.env_map.filtered_env_map.getXSize() == 16
        runtime.render_texture()
    reopened = Project.open(project.root)
    assert reopened.scene.component(entity.id, ReflectionProbe).strength == 0.75


def test_reflection_probe_rejects_invalid_color():
    with pytest.raises(ValueError, match="reflection probe"):
        ReflectionProbe((2, 0, 0))


def test_scene_transition_clears_atmosphere_and_reflection(tmp_path):
    first, _ = shadow_scene()
    mist = first.create("Mist")
    first.add_component(mist.id, Atmosphere((0.2, 0.25, 0.3), 0.03, 1))
    reflection = first.create("Reflection")
    first.add_component(reflection.id, ReflectionProbe((0.12, 0.14, 0.18)))
    project = Project.create(tmp_path / "project", first,
                             settings=ProjectSettings(render_pipeline="pbr", shadow_quality="low"))
    with Runtime(first, window=False, offscreen_size=(320, 240), project=project) as runtime:
        assert runtime._pbr.enable_fog and runtime._pbr.env_map is not None
        runtime.clear_scene()
        assert not runtime._pbr.enable_fog and runtime._pbr.env_map is None
        for _ in runtime.build_scene(make_room(), project):
            pass
        runtime.render_texture()
        assert not runtime._pbr.enable_fog and runtime._pbr.env_map is None


def test_shadow_setting_changes_reference_pixels(tmp_path):
    project = create_lit_project(tmp_path / "reference", "low")

    def capture(quality):
        project.settings = replace(project.settings, shadow_quality=quality)
        with Runtime(project.scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
            for _ in range(3):
                runtime.render_texture()
            image = PNMImage()
            assert runtime.window.getScreenshot(image)
            return tuple(tuple(image.getXel(x, y)) for x in range(20, 320, 20)
                         for y in range(20, 240, 20))

    off, low = capture("off"), capture("low")
    assert sum(abs(a - b) for first, second in zip(off, low)
               for a, b in zip(first, second)) > 0.1


def test_reference_editor_lighting_tools(tmp_path):
    from PySide6.QtWidgets import QApplication
    from loreengine.editor.window import EditorWindow

    app = QApplication.instance() or QApplication([])
    project = create_lit_project(tmp_path / "reference", "low")
    window = EditorWindow()
    try:
        window.projects.set_project(project)
        assert window.viewport.preview.runtime._pbr is not None
        assert window.viewport.preview.runtime._pbr.enable_fog
        window.scene_tools.reflection_preset.setCurrentText("Warm room")
        window.scene_tools.apply_reflection()
        assert any(component.color == (0.18, 0.13, 0.09)
                   for entity in window.document.scene.entities()
                   for component in window.document.scene.components(entity.id)
                   if isinstance(component, ReflectionProbe))
        window.scene_tools.key_light_preset.setCurrentText("Warm interior")
        window.scene_tools.add_key_light()
        assert sum(isinstance(component, DirectionalLight)
                   for entity in window.document.scene.entities()
                   for component in window.document.scene.components(entity.id)) == 1
        key = next(entity for entity in window.document.scene.entities() if entity.name == "Interior key light")
        assert window.document.scene.component(key.id, DirectionalLight).color == (0.48, 0.38, 0.28, 1)
        app.processEvents()
        assert not window.viewport.frame.isNull()
    finally:
        window.document.history.setClean()
        window.close()
        app.processEvents()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows exporter")
def test_lit_reference_runs_as_frozen_game(tmp_path):
    project = create_lit_project(tmp_path / "reference", "low")
    output = build(project.root, tmp_path / "game", startup="room")
    data = tmp_path / "player-data"
    env = dict(os.environ, LOCALAPPDATA=str(data))
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(output / f"{project.name}.exe")], cwd=tmp_path, env=env)
    try:
        deadline = monotonic() + 20
        while monotonic() < deadline and process.poll() is None:
            if log.is_file() and "Loaded scene" in log.read_text(encoding="utf-8"):
                break
            sleep(0.1)
        else:
            pytest.fail(f"Frozen lit game failed to load: {log.read_text(encoding='utf-8') if log.is_file() else 'no log'}")
        assert "Enabled PBR rendering" in log.read_text(encoding="utf-8")
    finally:
        process.terminate()
        process.wait(timeout=10)
