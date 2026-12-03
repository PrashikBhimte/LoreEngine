"""Generate an original multi-material, embedded-texture GLB stress prop."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import struct

from panda3d.core import Filename, PNMImage

from loreengine.assets.project import Project, Provenance
from loreengine.gameplay.room import make_room
from loreengine.runtime.components import LodModels, ModelAsset, StaticCollision
from loreengine.runtime.scene import Transform
from tools.stage03_fixture import generate
from tools.stage26_fixture import material_model


def create(directory, *, instances=256):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    source = material_model(directory / "source", "array")
    for suffix, base in (("base", (0.38, 0.45, 0.52)),
                         ("metalrough", (0.95, 0.42, 0.65)),
                         ("normal", (0.5, 0.5, 1.0))):
        image = PNMImage(512, 512)
        image.fill(*base)
        if suffix != "normal":
            for y in range(512):
                for x in range(512):
                    if (x // 32 + y // 32) % 2:
                        image.setXel(x, y, *(value * 0.75 for value in base))
        if not image.write(Filename.fromOsSpecific(str(source.parent / f"array-{suffix}.png"))):
            raise RuntimeError(f"Could not write Stage 28 {suffix} texture")
    document = json.loads(source.read_text(encoding="utf-8"))
    binary = bytearray((source.parent / document["buffers"][0].pop("uri")).read_bytes())
    for image in document["images"]:
        name = image.pop("uri")
        data = (source.parent / name).read_bytes()
        binary.extend(b"\0" * (-len(binary) % 4))
        image["bufferView"] = len(document["bufferViews"])
        image["mimeType"] = "image/png"
        document["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)})
        binary.extend(data)
    document["buffers"][0]["byteLength"] = len(binary)
    second = deepcopy(document["materials"][0])
    second["pbrMetallicRoughness"]["baseColorFactor"] = [0.5, 0.75, 0.9, 1]
    document["materials"].append(second)
    mesh = deepcopy(document["meshes"][0])
    mesh["primitives"][0]["material"] = 1
    document["meshes"].append(mesh)
    width = max(1, int(instances ** 0.5))
    document["nodes"] = [
        {"mesh": index % 2, "translation": [(index % width - width / 2) * 1.2,
                                            (index // width - width / 2) * 1.2, 0],
         "scale": [0.25, 0.25, 0.25]}
        for index in range(instances)
    ]
    document["scenes"][0]["nodes"] = list(range(instances))
    document["asset"]["generator"] = "LoreEngine Stage 28 original fixture"
    raw = json.dumps(document, separators=(",", ":")).encode("utf-8")
    raw += b" " * (-len(raw) % 4)
    binary.extend(b"\0" * (-len(binary) % 4))
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw
    chunks += struct.pack("<I4s", len(binary), b"BIN\0") + binary
    output = directory / "interior-props.glb"
    output.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
    return output


def create_project(directory, *, instances=256):
    directory = Path(directory)
    source = create(directory / "source", instances=instances)
    scene = make_room()
    project = Project.create(directory / "project", scene)
    record = project.import_asset(source, Provenance(
        "LoreEngine", "tools/stage28_fixture.py", "Original generated fixture", "Commercial reuse allowed"))
    entity = scene.create("Complex GLB reference")
    scene.set_transform(entity.id, Transform((0, 1, 0.35)))
    scene.add_component(entity.id, ModelAsset(record.id))
    project.save(scene)
    return project


def create_lod_project(directory):
    directory = Path(directory)
    project = create_project(directory, instances=16)
    generate(directory / "low")
    lower = project.import_asset(directory / "low" / "pyramid.glb", Provenance(
        "LoreEngine", "tools/stage03_fixture.py", "Original generated fixture", "Commercial reuse allowed"))
    high = next(item for item in project.scene.entities() if item.name == "Complex GLB reference")
    project.scene.add_component(high.id, LodModels((lower.id,), (8,)))
    collision = project.scene.create("Collision demonstration")
    project.scene.set_transform(collision.id, Transform((3, 0, 1)))
    project.scene.add_component(collision.id, ModelAsset(lower.id))
    project.scene.add_component(collision.id, StaticCollision((2, 2.4, 2), (0, 1.2, 0)))
    project.save(project.scene)
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--instances", type=int, default=256)
    parser.add_argument("--project", action="store_true", help="Create a saved reference project too")
    parser.add_argument("--lod-project", action="store_true", help="Create a saved LOD and collision example")
    args = parser.parse_args()
    if args.lod_project:
        print(create_lod_project(args.directory).root / "project.json")
    elif args.project:
        print(create_project(args.directory, instances=args.instances).root / "project.json")
    else:
        print(create(args.directory, instances=args.instances))


if __name__ == "__main__":
    main()
