import ctypes
import sys

import pytest

from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import BoxBody
from loreengine.runtime.demo import CAMERA_ID, CUBE_ID, make_demo_scene
from loreengine.runtime.scene import Scene, Transform


def test_bullet_gravity_collision_cleanup_and_restart():
    scene = make_demo_scene()
    with Runtime(scene, window=False) as runtime:
        assert runtime.world.getNumRigidBodies() == 2
        assert runtime.position(CUBE_ID)[2] == pytest.approx(6)
        for _ in range(30):
            runtime.advance(1 / 120)
        assert 5 < runtime.position(CUBE_ID)[2] < 6
        for _ in range(360):
            runtime.advance(1 / 120)
        assert runtime.position(CUBE_ID)[2] == pytest.approx(0.8, abs=0.03)
    assert runtime.world.getNumRigidBodies() == 0
    runtime.close()
    with pytest.raises(RuntimeError, match="closed"):
        runtime.advance(0)
    with Runtime(scene, window=False) as restarted:
        assert restarted.position(CUBE_ID)[2] == pytest.approx(6)


def test_input_events_move_camera_until_release():
    from direct.showbase.MessengerGlobal import messenger

    with Runtime(make_demo_scene(), window=False) as runtime:
        start = runtime.position(CAMERA_ID)
        messenger.send("w")
        runtime.advance(0.1)
        moved = runtime.position(CAMERA_ID)
        assert moved != start
        messenger.send("w-up")
        runtime.advance(0.1)
        assert runtime.position(CAMERA_ID) == moved
        messenger.send("d")
        messenger.send("a")
        runtime.advance(0.1)
        assert runtime.position(CAMERA_ID) == moved
    messenger.send("w")
    assert not runtime.input.active("forward")


def test_invalid_body_hierarchy_releases_application_and_bodies():
    scene = Scene()
    parent = scene.create("parent")
    scene.add_component(parent.id, BoxBody((1, 1, 1)))
    child = scene.create("child", parent=parent.id)
    scene.add_component(child.id, BoxBody((1, 1, 1)))
    with pytest.raises(ValueError, match="root entities"):
        Runtime(scene, window=False)
    with Runtime(make_demo_scene(), window=False):
        pass


def test_invalid_runtime_timing_does_not_advance_physics():
    with Runtime(make_demo_scene(), window=False) as runtime:
        for elapsed in (-1, float("inf"), float("nan")):
            with pytest.raises(ValueError, match="elapsed time"):
                runtime.advance(elapsed)
        assert runtime.position(CUBE_ID)[2] == pytest.approx(6)
        runtime.advance(60)
        assert 5.9 < runtime.position(CUBE_ID)[2] < 6


@pytest.mark.parametrize("close_method", ["escape", "title-bar"])
def test_native_window_renders_fixture_and_exits(close_method):
    from direct.showbase.MessengerGlobal import messenger
    from direct.task.TaskManagerGlobal import taskMgr
    from panda3d.core import PNMImage

    if close_method == "title-bar" and sys.platform != "win32":
        pytest.skip("the title-bar event check uses Win32")

    with Runtime(make_demo_scene()) as runtime:
        window = runtime.window

        def inspect_frame(task):
            if task.frame < 3:
                return task.cont
            frame = PNMImage()
            assert window.getScreenshot(frame)
            samples = [
                frame.getXel(x, y)
                for x in range(0, frame.getXSize(), 8)
                for y in range(0, frame.getYSize(), 8)
            ]
            assert any(pixel.y > pixel.x + 0.15 and pixel.y > pixel.z + 0.06 for pixel in samples)
            assert any(pixel.x > 0.25 and abs(pixel.y - pixel.x) < 0.15 for pixel in samples)
            if close_method == "title-bar":
                post = ctypes.windll.user32.PostMessageW
                post.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
                assert post(window.getWindowHandle().getIntHandle(), 0x0010, 0, 0)  # WM_CLOSE
            else:
                messenger.send("escape")
            return task.done

        def close_timeout(task):
            pytest.fail("native runtime did not stop after the close event")

        taskMgr.add(inspect_frame, "inspect test frame", sort=60)
        taskMgr.doMethodLater(5, close_timeout, "runtime close timeout")
        try:
            runtime.run()
        finally:
            taskMgr.remove("inspect test frame")
            taskMgr.remove("runtime close timeout")
    assert runtime.window is None
    assert not window.isValid()
