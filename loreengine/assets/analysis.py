"""Read-only glTF import diagnostics and project asset budgets."""

from dataclasses import dataclass
import base64
import json
from pathlib import Path
import struct

from panda3d.core import PNMImage, StringStream

from .formats import model_dependencies
from .paths import resolve_asset_path


@dataclass(frozen=True, slots=True)
class TextureProfile:
    name: str
    width: int
    height: int
    roles: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ModelReport:
    triangles: int
    materials: int
    texture_count: int
    texture_pixels: int
    dimensions_m: tuple[float, float, float] | None
    source_bytes: int
    dependency_bytes: int
    textures: tuple[TextureProfile, ...]
    material_maps: tuple[tuple[str, ...], ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ProjectBudget:
    asset_bytes: int
    model_triangles: int
    decoded_texture_bytes: int
    warnings: tuple[str, ...]


def _document(path):
    if path.suffix.lower() != ".glb":
        return json.loads(path.read_text(encoding="utf-8")), None
    with path.open("rb") as stream:
        header = stream.read(20)
        if len(header) != 20:
            raise ValueError("incomplete GLB header")
        magic, version, length, json_size, kind = struct.unpack("<4sIII4s", header)
        if magic != b"glTF" or version != 2 or kind != b"JSON" or length != path.stat().st_size:
            raise ValueError("invalid GLB header")
        document = json.loads(stream.read(json_size))
        chunk = stream.read(8)
        if len(chunk) != 8:
            return document, None
        size, kind = struct.unpack("<I4s", chunk)
        return document, stream.read(size) if kind == b"BIN\0" else None


def _image_size(data, name):
    image = PNMImage()
    if not image.read(StringStream(data), name):
        raise ValueError(f"could not decode model texture: {name}")
    return image.getXSize(), image.getYSize()


def _scene_geometry(document, accessors):
    mesh_counts = []
    mesh_bounds = []
    for mesh in document.get("meshes", []):
        count = 0
        bounds = []
        for primitive in mesh.get("primitives", []):
            if primitive.get("mode", 4) != 4:
                continue
            index = primitive.get("indices", primitive.get("attributes", {}).get("POSITION"))
            if type(index) is int and 0 <= index < len(accessors):
                count += accessors[index].get("count", 0) // 3
            position = primitive.get("attributes", {}).get("POSITION")
            if type(position) is int and 0 <= position < len(accessors):
                accessor = accessors[position]
                if "min" in accessor and "max" in accessor:
                    bounds.append((accessor["min"], accessor["max"]))
        mesh_counts.append(count)
        mesh_bounds.append(bounds)

    nodes = document.get("nodes", [])
    if not nodes:
        pairs = [pair for bounds in mesh_bounds for pair in bounds]
        triangles = sum(mesh_counts)
        unsupported = False
    else:
        scenes = document.get("scenes", [])
        scene_index = document.get("scene", 0)
        children = {child for node in nodes for child in node.get("children", [])}
        roots = scenes[scene_index].get("nodes", []) if scenes else [
            index for index in range(len(nodes)) if index not in children]
        triangles = 0
        pairs = []
        unsupported = False

        def visit(index, translation, scale, ancestry):
            nonlocal triangles, unsupported
            if index in ancestry or not 0 <= index < len(nodes):
                raise ValueError("invalid glTF node hierarchy")
            node = nodes[index]
            if "rotation" in node or "matrix" in node:
                unsupported = True
            local_position = node.get("translation", (0, 0, 0))
            local_scale = node.get("scale", (1, 1, 1))
            position = tuple(translation[axis] + scale[axis] * local_position[axis] for axis in range(3))
            world_scale = tuple(scale[axis] * local_scale[axis] for axis in range(3))
            mesh_index = node.get("mesh")
            if type(mesh_index) is int and 0 <= mesh_index < len(mesh_counts):
                triangles += mesh_counts[mesh_index]
                for low, high in mesh_bounds[mesh_index]:
                    endpoints = [(position[axis] + world_scale[axis] * low[axis],
                                  position[axis] + world_scale[axis] * high[axis]) for axis in range(3)]
                    pairs.append(([min(pair) for pair in endpoints], [max(pair) for pair in endpoints]))
            for child in node.get("children", []):
                visit(child, position, world_scale, ancestry | {index})

        for root in roots:
            visit(root, (0, 0, 0), (1, 1, 1), set())
    dimensions = None
    if pairs and not unsupported:
        dimensions = tuple(round(max(pair[1][axis] for pair in pairs) - min(pair[0][axis] for pair in pairs), 3)
                           for axis in range(3))
    return triangles, dimensions, unsupported


def analyze_model(path) -> ModelReport:
    """Inspect a validated glTF/GLB without changing or loading its scene."""
    path = Path(path)
    dependencies = model_dependencies(path)
    document, binary = _document(path)
    accessors = document.get("accessors", [])
    materials = document.get("materials", [])
    images = document.get("images", [])
    gltf_textures = document.get("textures", [])
    views = document.get("bufferViews", [])
    triangles, dimensions, _ = _scene_geometry(document, accessors)
    dependency_map = dict(dependencies)
    pixels = 0
    warnings = []
    material_maps = []
    roles = {index: set() for index in range(len(images))}
    for material in materials:
        mapped = []
        for label, info in (
            ("base color", material.get("pbrMetallicRoughness", {}).get("baseColorTexture")),
            ("metal/rough", material.get("pbrMetallicRoughness", {}).get("metallicRoughnessTexture")),
            ("normal", material.get("normalTexture")),
            ("occlusion", material.get("occlusionTexture")),
            ("emission", material.get("emissiveTexture")),
        ):
            if not isinstance(info, dict):
                continue
            texture_index = info.get("index")
            if type(texture_index) is not int or not 0 <= texture_index < len(gltf_textures):
                continue
            image_index = gltf_textures[texture_index].get("source")
            if type(image_index) is int and image_index in roles:
                roles[image_index].add(label)
                mapped.append(label)
        material_maps.append(tuple(mapped))
    profiles = []
    for index, item in enumerate(images):
        name = item.get("uri")
        if isinstance(name, str) and name in dependency_map:
            data = dependency_map[name].read_bytes()
        elif isinstance(name, str) and name.startswith("data:image/") and ";base64," in name:
            mime, encoded = name.split(",", 1)
            data = base64.b64decode(encoded, validate=True)
            name = "embedded.png" if "image/png" in mime else "embedded.jpg"
        elif "bufferView" in item:
            view = views[item["bufferView"]]
            start = view.get("byteOffset", 0)
            buffer_index = view.get("buffer", 0)
            buffer_info = document["buffers"][buffer_index]
            if "uri" in buffer_info:
                uri = buffer_info["uri"]
                if uri.startswith("data:"):
                    source = base64.b64decode(uri.split(",", 1)[1], validate=True)
                else:
                    source = resolve_asset_path(path.parent, uri).read_bytes()
            else:
                source = binary
            if source is None:
                raise ValueError("missing embedded image buffer")
            data = source[start:start + view["byteLength"]]
            name = "embedded.png" if item.get("mimeType") == "image/png" else "embedded.jpg"
        else:
            continue
        width, height = _image_size(data, name)
        pixels += width * height
        profiles.append(TextureProfile(name, width, height, tuple(sorted(roles[index]))))
        if max(width, height) > 2048:
            warnings.append(f"Texture {name} is {width}×{height}; profile for a 2048 px low-tier limit")
    if dimensions is None:
        warnings.append("Bounds need viewport verification; accessors or node transforms are unsupported")
    elif max(dimensions) < 0.05 or max(dimensions) > 100:
        warnings.append(f"Model spans {max(dimensions):g} m; verify authored units")
    if triangles > 100_000:
        warnings.append(f"{triangles:,} triangles; author a lower-detail LOD")
    if pixels * 4 * 4 / 3 > 64 * 1024 * 1024:
        warnings.append("Estimated decoded textures exceed the 64 MiB prop budget")
    total = path.stat().st_size + sum(resource.stat().st_size for _, resource in dependencies)
    if total > 50 * 1024 * 1024:
        warnings.append(f"{total / 1048576:.1f} MiB source package exceeds the 50 MiB prop budget")
    if not materials:
        warnings.append("No authored materials; inspect the imported look")
    return ModelReport(triangles, len(materials), len(images), pixels, dimensions,
                       path.stat().st_size, total - path.stat().st_size,
                       tuple(profiles), tuple(material_maps), tuple(warnings))


def analyze_project(project) -> ProjectBudget:
    """Summarize authored asset storage and estimated decoded texture cost."""
    files = set()
    triangles = pixels = 0
    for record in project.assets.values():
        source = project.path(record.id, record.kind)
        files.update(item for item in source.parent.rglob("*") if item.is_file())
        if record.kind == "model":
            report = analyze_model(source)
            triangles += report.triangles
            pixels += report.texture_pixels
        elif record.kind == "texture":
            image = PNMImage()
            if not image.read(StringStream(source.read_bytes()), source.name):
                raise ValueError(f"could not decode texture: {source.name}")
            pixels += image.getXSize() * image.getYSize()
    total = sum(item.stat().st_size for item in files)
    decoded = round(pixels * 4 * 4 / 3)
    warnings = []
    if total > 512 * 1048576:
        warnings.append("Project assets exceed the provisional 512 MiB package budget")
    if triangles > 1_000_000:
        warnings.append("Model assets exceed the provisional 1M triangle budget")
    if decoded > 512 * 1048576:
        warnings.append("Decoded texture estimate exceeds the provisional 512 MiB budget")
    return ProjectBudget(total, triangles, decoded, tuple(warnings))
