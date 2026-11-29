"""Disposable Windows feasibility probe."""

import argparse
from importlib import import_module
from pathlib import Path

from direct.showbase.ShowBase import ShowBase
from panda3d.core import CardMaker, PNMImage, WindowProperties, loadPrcFileData


def open_scene(*, offscreen=False, size=(640, 480)):
    loadPrcFileData("", "audio-library-name null\nsync-video false")
    base = ShowBase(windowType="none")
    try:
        props = WindowProperties()
        props.setTitle("LoreEngine Stage 00")
        props.setSize(*size)
        base.openDefaultWindow(props=props, type="offscreen" if offscreen else "onscreen")
        if base.win is None or not base.win.isValid():
            raise RuntimeError("Panda3D could not open a native graphics window")
        base.disableMouse()
        base.setBackgroundColor(0.06, 0.09, 0.16)
        base.cam.setPos(0, -6, 1)
        base.cam.lookAt(0, 0, 0)
        card = CardMaker("sample")
        card.setFrame(-1, 1, -1, 1)
        mesh = base.render.attachNewNode(card.generate())
        mesh.setTwoSided(True)
        mesh.setColor(0.2, 0.8, 0.6, 1)
        # A frozen build must include this dynamically imported module explicitly.
        step = import_module("behavior").HEADING_STEP
        base.accept("space", lambda: mesh.setH(mesh.getH() + step))
        base.accept("escape", base.taskMgr.stop)
        return base, mesh
    except BaseException:
        base.destroy()
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    # Panda3D exposes the executable directory as MAIN_DIR in frozen builds.
    from panda3d.core import ExecutionEnvironment

    directory = Path(ExecutionEnvironment.getEnvironmentVariable("MAIN_DIR"))
    if (directory / "sample.txt").read_text(encoding="utf-8").strip() != "LoreEngine Stage 00":
        raise RuntimeError("Unexpected sample asset")
    base, mesh = open_scene()
    try:
        if options.check:
            for _ in range(4):
                base.taskMgr.step()
            image = PNMImage()
            if not base.win.getScreenshot(image):
                raise RuntimeError("Could not read the native framebuffer")
            center = image.getXel(image.getXSize() // 2, image.getYSize() // 2)
            if center.y <= center.x + 0.2 or center.y <= center.z + 0.1:
                raise RuntimeError(f"Expected the teal card at the framebuffer center, got {center}")
            base.messenger.send("space")
            if mesh.getH() != 15:
                raise RuntimeError("Bundled behavior failed")
            print("Native window, asset and dynamic behavior verified", flush=True)
        else:
            base.run()
    finally:
        base.destroy()


if __name__ == "__main__":
    main()
