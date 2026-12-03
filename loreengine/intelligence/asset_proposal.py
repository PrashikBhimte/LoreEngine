"""Validate bounded, declarative prop descriptions from a local model."""

from dataclasses import dataclass
import json
from math import isfinite

from loreengine.runtime.components import BoxMesh, StaticCollision
from loreengine.runtime.scene import Scene, Transform


VECTOR = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
PART = {"type": "object", "properties": dict.fromkeys(("center", "size", "color"), VECTOR),
        "required": ["center", "size", "color"], "additionalProperties": False}
SCHEMA = {"type": "object", "properties": {"name": {"type": "string"},
          "parts": {"type": "array", "items": PART, "minItems": 1, "maxItems": 12}},
          "required": ["name", "parts"], "additionalProperties": False}


def request_prop(provider, prompt, cancelled):
    prompt = prompt.strip()
    if not 1 <= len(prompt) <= 1000:
        raise ValueError("Enter a prop description of up to 1,000 characters")
    crate = "crate" in prompt.casefold().split()
    schema = SCHEMA if not crate else {**SCHEMA, "properties": {
        **SCHEMA["properties"], "parts": {**SCHEMA["properties"]["parts"], "maxItems": 1}}}
    raw = provider.propose([
        {"role": "system", "content": "Design one recognizable game prop from up to 12 axis-aligned boxes. "
         "Use Z up, positions relative to the prop base, dimensions in meters, and RGB colors from 0 to 1. "
         "Centers must be within ±5 m and sizes from 0.01 to 5 m. Every box must touch or overlap another box "
         "in the same prop. For example a 1 m crate body centered at [0,0,0.5] has sides at x=±0.5. "
         "Return only the requested JSON."},
        {"role": "user", "content": prompt + (
            "\nDescribe only the single main crate body. The engine adds braces." if crate else "")},
    ], schema, cancelled)
    if raw is None:
        return None
    draft = parse_prop(raw)
    if not crate:
        return draft
    if len(draft.parts) != 1:
        raise ValueError("Expected one crate body")
    body = draft.parts[0]
    width, depth, height = (max(0.15, min(2, axis)) for axis in body.size)
    main = PropPart((0, 0, height / 2), (width, depth, height), body.color)
    trim = min(width, depth, height) * 0.12
    braces = tuple(
        PropPart((x * width / 2, y * depth / 2, height / 2), (trim, trim, height), (0.14, 0.13, 0.11), True)
        for x in (-1, 1) for y in (-1, 1)
    )
    return PropDescription(draft.name, (main, *braces))


def prop_scene(description):
    scene = Scene()
    root = scene.create(description.name)
    for index, part in enumerate(description.parts, 1):
        child = scene.create(f"Part {index}", parent=root.id)
        scene.set_transform(child.id, Transform(part.center))
        scene.add_component(child.id, BoxMesh(part.size, (*part.color, 1)))
    low = tuple(min(part.center[i] - part.size[i] / 2 for part in description.parts) for i in range(3))
    high = tuple(max(part.center[i] + part.size[i] / 2 for part in description.parts) for i in range(3))
    scene.add_component(root.id, StaticCollision(tuple(b - a for a, b in zip(low, high)),
                                                tuple((a + b) / 2 for a, b in zip(low, high))))
    return scene


@dataclass(frozen=True, slots=True)
class PropPart:
    center: tuple[float, float, float]
    size: tuple[float, float, float]
    color: tuple[float, float, float]
    metal_trim: bool = False


@dataclass(frozen=True, slots=True)
class PropDescription:
    name: str
    parts: tuple[PropPart, ...]


def _triple(values, minimum, maximum):
    if (not isinstance(values, list) or len(values) != 3
            or any(type(value) not in (int, float) or not minimum <= value <= maximum
                   or not isfinite(value) for value in values)):
        raise ValueError("Expected three finite numbers within prop limits")
    return tuple(values)


def parse_prop(raw: str) -> PropDescription:
    if len(raw) > 8192:
        raise ValueError("Prop description exceeds the size limit")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.keys() != {"name", "parts"}:
        raise ValueError("Expected a prop name and parts")
    name, parts = data["name"], data["parts"]
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64 or not name.isprintable():
        raise ValueError("Expected a printable prop name")
    if not isinstance(parts, list) or not 1 <= len(parts) <= 12:
        raise ValueError("Expected one to twelve prop parts")
    result = []
    for part in parts:
        if not isinstance(part, dict) or part.keys() != {"center", "size", "color"}:
            raise ValueError("Prop parts require center, size and color")
        result.append(PropPart(_triple(part["center"], -5, 5),
                               _triple(part["size"], 0.01, 5),
                               _triple(part["color"], 0, 1)))
    pending = result[1:]
    connected = [result[0]]
    while pending:
        joined = [part for part in pending if any(
            all(abs(a - b) <= (width + other_width) / 2 + 0.001
                for a, b, width, other_width in zip(part.center, other.center, part.size, other.size))
            for other in connected)]
        if not joined:
            raise ValueError("The draft contains disconnected parts. Try a simpler description.")
        connected.extend(joined)
        pending = [part for part in pending if part not in joined]
    return PropDescription(name.strip(), tuple(result))
