"""Data carried by the Stage 01 runtime scene."""

from dataclasses import dataclass
from math import isfinite

from .scene import _finite_vector


@dataclass(frozen=True, slots=True)
class BoxMesh:
    size: tuple[float, float, float]
    color: tuple[float, float, float, float]

    def __post_init__(self):
        size = _finite_vector(self.size, 3, "mesh size")
        if min(size) <= 0:
            raise ValueError("mesh size must be positive")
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
