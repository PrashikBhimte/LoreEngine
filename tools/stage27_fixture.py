"""Create original low/high interior lighting reference projects."""

import argparse
from dataclasses import replace
from pathlib import Path

from panda3d.core import NodePath

from loreengine.runtime.components import Atmosphere, DirectionalLight, ReflectionProbe
from loreengine.runtime.scene import Transform
from tools.stage26_fixture import create as create_pbr_project


def create(directory, quality):
    if quality not in ("low", "high"):
        raise ValueError("Choose low or high lighting quality")
    project = create_pbr_project(Path(directory))
    scene = project.scene
    for entity in scene.entities():
        if entity.name in ("Metal PBR reference", "Stone PBR reference"):
            x = -2.0 if entity.name.startswith("Metal") else 2.0
            scene.set_transform(entity.id, Transform((x, 1.0, 0.85), scale=(0.45, 0.45, 0.45)))
    light = scene.create("Interior key light")
    pose = NodePath("interior key light pose")
    pose.setPos(-3, -4, 3.0)
    pose.lookAt(0, 1, 1)
    rotation = pose.getQuat()
    scene.set_transform(light.id, Transform(tuple(pose.getPos()),
                                            (rotation.getI(), rotation.getJ(), rotation.getK(), rotation.getR())))
    scene.add_component(light.id, DirectionalLight((0.35, 0.40, 0.48, 1)))
    reflection = scene.create("Static room reflection")
    scene.add_component(reflection.id, ReflectionProbe((0.12, 0.13, 0.15), 0.7))
    atmosphere = scene.create("Subtle interior haze")
    scene.add_component(atmosphere.id, Atmosphere((0.12, 0.14, 0.17), 0.012, 1))
    project.settings = replace(project.settings, shadow_quality=quality)
    project.save(scene)
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for quality in ("low", "high"):
        project = create(args.directory / quality, quality)
        print(f"{quality}: {project.root / 'project.json'}")


if __name__ == "__main__":
    main()
