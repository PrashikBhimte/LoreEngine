"""Launch the Stage 01 cube and ground scene."""

import logging
from uuid import UUID

from panda3d.core import Quat

from .backend import Runtime
from .components import AmbientLight, BoxBody, BoxMesh, Camera, DirectionalLight, PointLight
from .scene import Scene, Transform


CUBE_ID = UUID(int=1)
GROUND_ID = UUID(int=2)
CAMERA_ID = UUID(int=3)


def _rotation(heading, pitch):
    quat = Quat()
    quat.setHpr((heading, pitch, 0))
    return quat.getI(), quat.getJ(), quat.getK(), quat.getR()


def make_demo_scene() -> Scene:
    scene = Scene()
    cube = scene.create("Falling cube", entity_id=CUBE_ID)
    scene.set_transform(cube.id, Transform(position=(0, 0, 6)))
    scene.add_component(cube.id, BoxMesh((1.6, 1.6, 1.6), (0.12, 0.82, 0.64, 1)))
    scene.add_component(cube.id, BoxBody((1.6, 1.6, 1.6), mass=2))
    ground = scene.create("Ground", entity_id=GROUND_ID)
    scene.set_transform(ground.id, Transform(position=(0, 0, -0.25)))
    scene.add_component(ground.id, BoxMesh((16, 16, 0.5), (0.43, 0.48, 0.57, 1)))
    scene.add_component(ground.id, BoxBody((16, 16, 0.5)))

    camera = scene.create("Camera", entity_id=CAMERA_ID)
    scene.set_transform(camera.id, Transform((8, -14, 7), _rotation(30, -15)))
    scene.add_component(camera.id, Camera())
    fill = scene.create("Ambient light", entity_id=UUID(int=4))
    scene.add_component(fill.id, AmbientLight((0.34, 0.36, 0.43, 1)))
    sun = scene.create("Directional light", entity_id=UUID(int=5))
    scene.set_transform(sun.id, Transform(rotation=_rotation(-35, -60)))
    scene.add_component(sun.id, DirectionalLight((0.75, 0.72, 0.66, 1)))
    lamp = scene.create("Point light", entity_id=UUID(int=6))
    scene.set_transform(lamp.id, Transform(position=(4, -5, 6)))
    scene.add_component(lamp.id, PointLight((0.30, 0.26, 0.22, 1)))
    return scene


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.info("Camera: WASD move, Q/E descend/ascend, arrows look, Esc exit")
    with Runtime(make_demo_scene()) as runtime:
        runtime.run()


if __name__ == "__main__":
    main()
