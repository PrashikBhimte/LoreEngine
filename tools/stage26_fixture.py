"""Create an original two-material glTF project for V3 rendering checks."""

import argparse
import json
from pathlib import Path

from panda3d.core import Filename, PNMImage

from loreengine.assets.project import Project, Provenance
from loreengine.assets.settings import ProjectSettings
from loreengine.gameplay.room import make_room
from loreengine.runtime.components import ModelAsset
from loreengine.runtime.scene import Transform
from tools.stage03_fixture import pyramid_data


ORIGIN = Provenance("LoreEngine", "tools/stage26_fixture.py", "Original generated fixture",
                    "Commercial reuse allowed")


def material_model(directory, name="metal", *, metallic=0.85, roughness=0.35,
                   color=(0.75, 0.25, 0.1)):
    directory.mkdir(parents=True, exist_ok=True)
    document, binary = pyramid_data()
    document["buffers"][0]["uri"] = f"{name}-geometry.bin"
    image_names = [f"{name}-{suffix}.png" for suffix in ("base", "metalrough", "normal")]
    document["images"] = [{"uri": image} for image in image_names]
    document["textures"] = [{"source": index} for index in range(3)]
    document["materials"][0]["pbrMetallicRoughness"].update({
        "baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1},
        "metallicFactor": metallic, "roughnessFactor": roughness,
    })
    document["materials"][0]["normalTexture"] = {"index": 2}
    path = directory / f"{name}.gltf"
    path.write_text(json.dumps(document), encoding="utf-8")
    (directory / f"{name}-geometry.bin").write_bytes(binary)
    for image_name, pixel in zip(image_names, (color, (1, roughness, metallic), (0.5, 0.5, 1))):
        image = PNMImage(4, 4)
        image.fill(*pixel)
        if not image.write(Filename.fromOsSpecific(str(directory / image_name))):
            raise RuntimeError(f"Could not write {image_name}")
    return path


def create(directory):
    directory = Path(directory)
    if directory.exists():
        raise FileExistsError("Choose a fresh Stage 26 fixture directory")
    scene = make_room()
    project = Project.create(directory / "project", scene,
                             settings=ProjectSettings(version="3.0.0", render_pipeline="pbr"))
    for name, x, metallic, roughness, color in (
        ("metal", -1.5, 0.85, 0.25, (0.75, 0.38, 0.12)),
        ("stone", 1.5, 0.0, 0.9, (0.42, 0.5, 0.58)),
    ):
        model = project.import_asset(material_model(directory / "source", name, metallic=metallic,
                                                    roughness=roughness, color=color), ORIGIN)
        entity = scene.create(f"{name.title()} PBR reference")
        scene.set_transform(entity.id, Transform((x, -0.5, 0)))
        scene.add_component(entity.id, ModelAsset(model.id))
    project.save(scene)
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    project = create(args.directory)
    print(f"PBR reference project: {project.root / 'project.json'}")


if __name__ == "__main__":
    main()
