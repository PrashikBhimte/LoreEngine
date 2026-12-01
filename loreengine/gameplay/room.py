"""Procedural Stage 05 room and original interaction cues."""

from math import pi, sin
from pathlib import Path
import struct
from uuid import UUID
import wave

from loreengine.assets.project import Project, Provenance
from loreengine.runtime.components import AmbientLight, BoxBody, BoxMesh, Camera, PointLight
from loreengine.runtime.scene import Scene, Transform


DOOR = UUID(int=1)
KEY = UUID(int=2)
NOTE = UUID(int=3)
SWITCH = UUID(int=4)
ROOM_LIGHT = UUID(int=5)
SPAWN = (0, -3.7, 1.7)


def is_room_scene(scene):
    try:
        for entity_id in (DOOR, KEY, NOTE, SWITCH):
            scene.component(entity_id, BoxBody)
        scene.component(ROOM_LIGHT, PointLight)
    except KeyError:
        return False
    return True


def make_room():
    scene = Scene()

    def box(name, position, size, color, *, entity_id=None, solid=True):
        entity = scene.create(name, entity_id=entity_id)
        scene.set_transform(entity.id, Transform(position=position))
        # Smaller faces make the flashlight visible with vertex lighting.
        scene.add_component(entity.id, BoxMesh(size, (*color, 1), segment_size=0.36))
        if solid:
            scene.add_component(entity.id, BoxBody(size))

    wall = (0.28, 0.36, 0.39)
    dark = (0.16, 0.21, 0.24)
    brass = (0.95, 0.68, 0.19)
    box("Floor", (0, 1.8, -0.15), (10.4, 14, 0.3), (0.25, 0.27, 0.29))
    box("Ceiling", (0, 1.8, 3.5), (10.4, 14, 0.2), dark)
    box("West wall", (-5, 1.8, 1.7), (0.25, 14, 3.4), wall)
    box("East wall", (5, 1.8, 1.7), (0.25, 14, 3.4), wall)
    box("South wall", (0, -5, 1.7), (10, 0.25, 3.4), wall)
    box("Corridor end", (0, 8.65, 1.7), (10, 0.25, 3.4), wall)
    for x in (-3, 3):
        box("Exit wall", (x, 5, 1.7), (4.2, 0.34, 3.4), wall)
    box("Lintel", (0, 5, 3.1), (1.8, 0.34, 0.6), dark)
    box("Exit door", (0, 5, 1.36), (1.78, 0.22, 2.72), (0.48, 0.25, 0.13), entity_id=DOOR)
    box("Key pedestal", (-2.8, -0.45, 0.54), (0.86, 0.75, 1.08), dark)
    box("Brass key", (-2.8, -0.73, 1.23), (0.40, 0.19, 0.26), brass, entity_id=KEY)
    box("Note pedestal", (2.55, 0.9, 0.61), (0.95, 0.81, 1.22), dark)
    box("Maintenance note", (2.55, 0.46, 1.33), (0.62, 0.10, 0.44), (0.83, 0.81, 0.63), entity_id=NOTE)
    box("Light switch", (3.6, 4.72, 1.45), (0.42, 0.19, 0.52), (0.38, 0.8, 0.73), entity_id=SWITCH)
    for x in (-3.75, 3.75):
        box("Wall trim", (x, 4.8, 2.16), (2.6, 0.06, 0.09), brass, solid=False)
    for y in (-3, -1, 1, 3):
        box("Floor stripe", (0, y, 0.006), (0.12, 0.64, 0.012), (0.63, 0.49, 0.23), solid=False)
    camera = scene.create("Player view")
    scene.set_transform(camera.id, Transform(SPAWN))
    scene.add_component(camera.id, Camera(74))
    ambient = scene.create("Ambient")
    scene.add_component(ambient.id, AmbientLight((0.38, 0.38, 0.44, 1)))
    light = scene.create("Room light", entity_id=ROOM_LIGHT)
    scene.set_transform(light.id, Transform(position=(0, 0, 3.18)))
    scene.add_component(light.id, PointLight((0.8, 0.76, 0.68, 1)))
    corridor = scene.create("Corridor light")
    scene.set_transform(corridor.id, Transform(position=(0, 7, 2.8)))
    scene.add_component(corridor.id, PointLight((0.32, 0.59, 0.59, 1)))
    return scene


def make_dispatch():
    scene = Scene()
    for name, position, size, color in (
        ("Floor", (0, 0, -0.15), (8, 8, 0.3), (0.32, 0.33, 0.28)),
        ("Rear wall", (0, -4, 1.6), (8, 0.2, 3.2), (0.27, 0.36, 0.34)),
        ("Dispatch wall", (0, 4, 1.6), (8, 0.2, 3.2), (0.27, 0.36, 0.34)),
        ("West wall", (-4, 0, 1.6), (0.2, 8, 3.2), (0.27, 0.36, 0.34)),
        ("East wall", (4, 0, 1.6), (0.2, 8, 3.2), (0.27, 0.36, 0.34)),
        ("Dispatch desk", (0, 2.3, 0.55), (2.8, 0.85, 1.1), (0.45, 0.30, 0.16)),
    ):
        entity = scene.create(name)
        scene.set_transform(entity.id, Transform(position))
        scene.add_component(entity.id, BoxMesh(size, (*color, 1), 0.36))
        scene.add_component(entity.id, BoxBody(size))
    camera = scene.create("Player view")
    scene.set_transform(camera.id, Transform((0, -2.1, 0.8)))
    scene.add_component(camera.id, Camera(74))
    ambient = scene.create("Ambient")
    scene.add_component(ambient.id, AmbientLight((0.40, 0.42, 0.45, 1)))
    light = scene.create("Desk light", entity_id=ROOM_LIGHT)
    scene.set_transform(light.id, Transform(position=(0, 2.2, 2.85)))
    scene.add_component(light.id, PointLight((0.9, 0.84, 0.69, 1)))
    return scene


def prepare_audio(directory: Path, scene):
    project = Project.create(directory / "project", scene)
    origin = Provenance(
        "LoreEngine", "Procedural cues in loreengine/gameplay/room.py", "docs/stages/05-fixture-license.md",
        "Redistribution allowed",
    )
    cues = {}
    for name, frequency in (("key", 784), ("door", 330), ("switch", 520)):
        path = directory / f"{name}.wav"
        rate, count = 16000, 4000
        samples = [
            int(8500 * min(1, index / 96) * (1 - index / count) * sin(2 * pi * frequency * index / rate))
            for index in range(count)
        ]
        with wave.open(str(path), "wb") as stream:
            stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            stream.writeframes(struct.pack(f"<{count}h", *samples))
        cues[name] = project.import_asset(path, origin).id
    project.save(scene)
    return project, cues
