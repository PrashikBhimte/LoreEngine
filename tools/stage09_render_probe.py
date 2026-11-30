"""Render a fixed room frame using the Panda3D build on the Python import path."""

import argparse
from hashlib import sha256
from pathlib import Path

from panda3d.bullet import get_bullet_version
from panda3d.core import PandaSystem

from loreengine.gameplay.room import make_room
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import Atmosphere


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    scene = make_room()
    scene.add_component(scene.create("Fog sample").id, Atmosphere((0.29, 0.40, 0.55), 0.09, 0.83))
    with Runtime(scene, offscreen_size=(320, 240), camera_controls=False, sync_video=False) as runtime:
        runtime.view_camera.setPosHpr(runtime.scene_root, 0, -3.7, 1.7, 0, -5, 0)
        for _ in range(3):
            texture = runtime.render_texture()
        pixels = bytes(texture.getRamImageAs("RGB"))
        if (texture.getXSize(), texture.getYSize()) != (320, 240) or len(set(pixels)) <= 35:
            raise RuntimeError("Room probe did not render the expected frame")
        with args.output.open("xb") as stream:
            stream.write(pixels)
    print(PandaSystem.getVersionString(), f"Bullet {get_bullet_version()}", sha256(pixels).hexdigest())


if __name__ == "__main__":
    main()
