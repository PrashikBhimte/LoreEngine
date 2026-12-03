"""Build textured glTF meshes from validated box prop descriptions."""

import json
from math import sin
from pathlib import Path
import struct

from panda3d.core import Filename, PNMImage


def write_model(directory, name, parts, *, finish="wood"):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    image = PNMImage(128, 128)
    for y in range(128):
        for x in range(128):
            if finish == "wood":
                shade = 0.76 + 0.16 * sin(y * 0.85 + 0.65 * sin(x * 0.12)) + 0.06 * sin(y * 2.1)
            else:
                shade = 0.86 + 0.09 * sin(y * 1.7) + 0.03 * sin(x * 2.3 + y)
            image.setXel(x, y, shade, shade, shade)
    if not image.write(Filename.fromOsSpecific(str(directory / "finish.png"))):
        raise OSError("Could not write the prop texture")

    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
           "nodes": [{"mesh": 0}], "meshes": [{"primitives": []}], "materials": [],
           "images": [{"uri": "finish.png"}], "textures": [{"source": 0}],
           "bufferViews": [], "accessors": []}
    binary = bytearray()

    def accessor(rows, kind):
        offset = len(binary)
        for row in rows:
            binary.extend(struct.pack(f"<{len(row)}f", *row))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(binary) - offset})
        result = {"bufferView": view, "componentType": 5126, "count": len(rows), "type": kind}
        if kind == "VEC3":
            result.update(min=[min(axis) for axis in zip(*rows)], max=[max(axis) for axis in zip(*rows)])
        doc["accessors"].append(result)
        return len(doc["accessors"]) - 1

    def gltf(vector):
        x, y, z = vector
        return x, z, -y

    for part in parts:
        positions, normals, uv = [], [], []
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for sign in (-1, 1):
                normal = [0, 0, 0]
                normal[axis] = sign
                for s, t in ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)):
                    point = list(part.center)
                    point[axis] += sign * part.size[axis] / 2
                    point[u] += (s - 0.5) * part.size[u]
                    point[v] += sign * (t - 0.5) * part.size[v]
                    positions.append(gltf(point))
                    normals.append(gltf(normal))
                    uv.append((s, t))
        material = len(doc["materials"])
        metallic = finish == "metal" or part.metal_trim
        surface = {} if part.metal_trim else {"baseColorTexture": {"index": 0}}
        doc["materials"].append({"pbrMetallicRoughness": {
            "baseColorFactor": [*part.color, 1], **surface,
            "metallicFactor": 0.65 if metallic else 0,
            "roughnessFactor": 0.42 if metallic else 0.82}})
        doc["meshes"][0]["primitives"].append({"material": material, "attributes": {
            "POSITION": accessor(positions, "VEC3"), "NORMAL": accessor(normals, "VEC3"),
            "TEXCOORD_0": accessor(uv, "VEC2")}})
    doc["buffers"] = [{"uri": "mesh.bin", "byteLength": len(binary)}]
    (directory / "mesh.bin").write_bytes(binary)
    path = directory / f"{name}.gltf"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path
