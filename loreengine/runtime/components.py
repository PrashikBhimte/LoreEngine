"""Data carried by the Stage 01 runtime scene."""

from dataclasses import dataclass
from math import isfinite
from uuid import UUID

from .scene import _finite_vector


@dataclass(frozen=True, slots=True)
class BoxMesh:
    size: tuple[float, float, float]
    color: tuple[float, float, float, float]
    segment_size: float | None = None

    def __post_init__(self):
        size = _finite_vector(self.size, 3, "mesh size")
        if min(size) <= 0:
            raise ValueError("mesh size must be positive")
        if self.segment_size is not None and (not isfinite(self.segment_size) or self.segment_size <= 0):
            raise ValueError("mesh segment size must be positive and finite")
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "color", _finite_vector(self.color, 4, "mesh color"))


@dataclass(frozen=True, slots=True)
class BoxBody:
    size: tuple[float, float, float]
    mass: float = 0.0

    def __post_init__(self):
        size = _finite_vector(self.size, 3, "body size")
        if min(size) <= 0 or not isfinite(self.mass) or self.mass < 0:
            raise ValueError("body requires positive dimensions and a finite nonnegative mass")
        object.__setattr__(self, "size", size)


@dataclass(frozen=True, slots=True)
class StaticCollision:
    """A static box proxy aligned to an imported model's local bounds."""

    size: tuple[float, float, float]
    center: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self):
        size = _finite_vector(self.size, 3, "collision proxy size")
        center = _finite_vector(self.center, 3, "collision proxy center")
        if min(size) <= 0:
            raise ValueError("collision proxy size must be positive")
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "center", center)


@dataclass(frozen=True, slots=True)
class Camera:
    fov: float = 60.0

    def __post_init__(self):
        if not 0 < self.fov < 180:
            raise ValueError("camera field of view must be between 0 and 180 degrees")


@dataclass(frozen=True, slots=True)
class AmbientLight:
    color: tuple[float, float, float, float]

    def __post_init__(self):
        object.__setattr__(self, "color", _finite_vector(self.color, 4, "light color"))


@dataclass(frozen=True, slots=True)
class DirectionalLight(AmbientLight):
    pass


@dataclass(frozen=True, slots=True)
class PointLight(AmbientLight):
    pass


@dataclass(frozen=True, slots=True)
class ReflectionProbe:
    """Uniform static room reflection for the low-cost PBR path."""

    color: tuple[float, float, float]
    strength: float = 1.0

    def __post_init__(self):
        color = _finite_vector(self.color, 3, "reflection color")
        if any(not 0 <= channel <= 1 for channel in color) or not isfinite(self.strength) or not 0 <= self.strength <= 1:
            raise ValueError("invalid reflection probe")
        object.__setattr__(self, "color", color)


@dataclass(frozen=True, slots=True)
class ModelAsset:
    asset_id: UUID


@dataclass(frozen=True, slots=True)
class LodModels:
    """One or two lower-detail models and their increasing switch distances."""

    asset_ids: tuple[UUID, ...]
    distances: tuple[float, ...]

    def __post_init__(self):
        ids = tuple(self.asset_ids)
        distances = _finite_vector(self.distances, len(ids), "LOD distances")
        if not 1 <= len(ids) <= 2 or any(not isinstance(value, UUID) for value in ids):
            raise ValueError("LOD requires one or two model assets")
        if any(value <= 0 for value in distances) or tuple(sorted(distances)) != distances or len(set(distances)) != len(distances):
            raise ValueError("LOD distances must be positive and increasing")
        if len(set(ids)) != len(ids):
            raise ValueError("LOD model assets must be distinct")
        object.__setattr__(self, "asset_ids", ids)
        object.__setattr__(self, "distances", distances)


@dataclass(frozen=True, slots=True)
class MaterialOverride:
    tint: tuple[float, float, float, float] | None = None
    texture_id: UUID | None = None

    def __post_init__(self):
        if self.tint is not None:
            tint = _finite_vector(self.tint, 4, "material tint")
            if any(not 0 <= value <= 1 for value in tint):
                raise ValueError("material tint channels must be between zero and one")
            object.__setattr__(self, "tint", tint)


@dataclass(frozen=True, slots=True)
class ScriptBinding:
    path: str
    overrides: tuple[tuple[str, bool | int | float | str], ...] = ()

    def __post_init__(self):
        if not isinstance(self.path, str) or not self.path.startswith("scripts/") or not self.path.endswith(".py"):
            raise ValueError("script must be a .py file under scripts/")
        pairs = tuple(tuple(pair) for pair in self.overrides)
        keys = set()
        for name, value in pairs:
            if not isinstance(name, str) or name in keys or type(value) not in (str, bool, int, float):
                raise ValueError("script overrides require unique scalar properties")
            if type(value) is float and not isfinite(value):
                raise ValueError("script overrides require finite values")
            keys.add(name)
        object.__setattr__(self, "overrides", pairs)


@dataclass(frozen=True, slots=True)
class TriggerBox:
    size: tuple[float, float, float]

    def __post_init__(self):
        size = _finite_vector(self.size, 3, "trigger size")
        if min(size) <= 0:
            raise ValueError("trigger size must be positive")
        object.__setattr__(self, "size", size)


@dataclass(frozen=True, slots=True)
class Atmosphere:
    color: tuple[float, float, float]
    density: float
    light_scale: float

    def __post_init__(self):
        color = _finite_vector(self.color, 3, "fog color")
        if (any(not 0 <= value <= 1 for value in color) or not 0 <= self.density <= 1
                or not 0 <= self.light_scale <= 3):
            raise ValueError("invalid atmosphere settings")
        object.__setattr__(self, "color", color)
