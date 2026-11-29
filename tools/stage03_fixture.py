"""Generate the original Stage 03 pyramid, checker texture and WAV tone."""

import argparse
import json
from math import hypot, pi, sin
from pathlib import Path
import struct
import wave

from panda3d.core import Filename, PNMImage


def pyramid_data():
    corners = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1), (0, 2.4, 0)]
    faces = [(0, 1, 2), (0, 2, 3), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)]
    positions, normals, uv = [], [], []
    for face in faces:
        a, b, c = (corners[i] for i in face)
        u, v = ([end - start for end, start in zip(point, a)] for point in (b, c))
        normal = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        size = hypot(*normal)
        for point, coordinate in zip((a, b, c), ((0, 0), (1, 0), (0.5, 1))):
            positions.extend(point)
            normals.extend(value / size for value in normal)
            uv.extend(coordinate)
    arrays = [struct.pack(f"<{len(values)}f", *values) for values in (positions, normals, uv)]
    binary = b"".join(arrays)
    document = {
        "asset": {"version": "2.0", "generator": "LoreEngine Stage 03 fixture"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {
            "baseColorFactor": [0.9, 0.9, 0.9, 1], "metallicFactor": 0, "roughnessFactor": 0.8,
        }}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": sum(map(len, arrays[:index])), "byteLength": len(data), "target": 34962}
            for index, data in enumerate(arrays)
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 18, "type": "VEC3", "min": [-1, 0, -1], "max": [1, 2.4, 1]},
            {"bufferView": 1, "componentType": 5126, "count": 18, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": 18, "type": "VEC2"},
        ],
    }
    return document, binary


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    document, binary = pyramid_data()
    raw = json.dumps(document, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw
    chunks += struct.pack("<I4s", len(binary), b"BIN\x00") + binary
    (directory / "pyramid.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
    checker = PNMImage(64, 64)
    for y in range(64):
        for x in range(64):
            value = 0.9 if (x // 8 + y // 8) % 2 else 0.2
            checker.setXel(x, y, value, value, value)
    if not checker.write(Filename.fromOsSpecific(str(directory / "checker.png"))):
        raise RuntimeError("could not write checker.png")
    with wave.open(str(directory / "tone.wav"), "wb") as stream:
        stream.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        samples = [int(2800 * (1 - i / 6400) * sin(2 * pi * 440 * i / 16000)) for i in range(6400)]
        stream.writeframes(struct.pack("<6400h", *samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    generate(args.directory)
    print(f"Created Stage 03 fixtures in {args.directory}")


if __name__ == "__main__":
    main()
