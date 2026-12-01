"""Local-only asset inspection for the supported importer formats."""

import json
from pathlib import Path
import struct
from urllib.parse import unquote

from panda3d.core import PNMImage, StringStream

from .paths import resolve_asset_path


KINDS = {".glb": "model", ".gltf": "model", ".png": "texture", ".jpg": "texture",
         ".jpeg": "texture", ".wav": "audio", ".prefab": "prefab", ".ttf": "font", ".otf": "font"}


def read_texture_image(path):
    image = PNMImage()
    if not image.read(StringStream(path.read_bytes()), path.name):
        raise ValueError(f"could not decode texture: {path.name}")
    return image


def model_dependencies(path: Path) -> tuple[tuple[str, Path], ...]:
    """Inspect model resource references before giving it to the native loader."""
    if path.suffix.lower() == ".glb":
        with path.open("rb") as stream:
            header = stream.read(20)
            if len(header) != 20:
                raise ValueError("incomplete GLB header")
            magic, version, length, json_size, kind = struct.unpack("<4sIII4s", header)
            if (magic != b"glTF" or version != 2 or kind != b"JSON"
                    or length != path.stat().st_size or json_size > length - 20):
                raise ValueError("invalid glTF 2.0 binary header")
            document = json.loads(stream.read(json_size))
    else:
        document = json.loads(path.read_text(encoding="utf-8"))
    asset = document.get("asset") if isinstance(document, dict) else None
    if not isinstance(asset, dict) or asset.get("version") != "2.0":
        raise ValueError("expected a glTF 2.0 document")
    dependencies = {}
    for field, suffixes in (("buffers", {".bin"}), ("images", {".jpg", ".jpeg", ".png"})):
        entries = document.get(field, [])
        if not isinstance(entries, list) or any(not isinstance(entry, dict) for entry in entries):
            raise ValueError(f"invalid glTF {field}")
        for entry in entries:
            uri = entry.get("uri")
            if uri is None:
                continue
            if isinstance(uri, str) and uri.startswith("data:"):
                if field == "buffers" and not uri.startswith((
                    "data:application/octet-stream;base64,", "data:application/gltf-buffer;base64,",
                )):
                    raise ValueError("unsupported embedded glTF buffer encoding")
                continue
            if not isinstance(uri, str) or any(char in uri for char in "?#") or uri != unquote(uri):
                raise ValueError("only direct, unescaped project-relative glTF resources are supported")
            target = resolve_asset_path(path.parent, uri)
            suffix = target.suffix if field == "buffers" else target.suffix.lower()
            if suffix not in suffixes:
                raise ValueError(f"unsupported glTF {field} resource: {uri}")
            if not target.is_file():
                raise FileNotFoundError(f"missing glTF resource: {uri}")
            dependencies[uri] = target
    return tuple(dependencies.items())
