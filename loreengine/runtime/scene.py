"""In-memory scene identities, local transforms, and component ownership."""

from dataclasses import dataclass, field
from math import hypot, isfinite
from typing import TypeVar
from uuid import UUID, uuid4


Component = TypeVar("Component")


def _finite_vector(values, length: int, name: str) -> tuple[float, ...]:
    vector = tuple(float(value) for value in values)
    if len(vector) != length or not all(isfinite(value) for value in vector):
        raise ValueError(f"{name} requires {length} finite values")
    return vector


@dataclass(frozen=True, slots=True)
class Transform:
    """Local position in meters, XYZW quaternion, and per-axis scale."""

    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0)
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)

    def __post_init__(self):
        position = _finite_vector(self.position, 3, "position")
        rotation = _finite_vector(self.rotation, 4, "rotation")
        scale = _finite_vector(self.scale, 3, "scale")
        largest = max(map(abs, rotation))
        if largest == 0:
            raise ValueError("rotation quaternion must be nonzero")
        scaled = tuple(value / largest for value in rotation)
        length = hypot(*scaled)
        object.__setattr__(self, "position", position)
        object.__setattr__(self, "rotation", tuple(value / length for value in scaled))
        object.__setattr__(self, "scale", scale)


@dataclass(frozen=True, slots=True)
class Entity:
    id: UUID
    name: str
    parent: UUID | None


@dataclass(slots=True)
class _Record:
    entity: Entity
    components: dict[type, object] = field(default_factory=dict)


class Scene:
    """Owns entities and their components. Parents must precede their children."""

    def __init__(self):
        self._records: dict[UUID, _Record] = {}

    def create(self, name: str, *, entity_id: UUID | None = None, parent: UUID | None = None) -> Entity:
        if entity_id is None:
            entity_id = uuid4()
        if not isinstance(entity_id, UUID):
            raise TypeError("entity_id must be a UUID")
        if entity_id in self._records:
            raise ValueError(f"Duplicate entity ID: {entity_id}")
        if parent is not None and parent not in self._records:
            raise KeyError(parent)
        entity = Entity(entity_id, name, parent)
        self._records[entity_id] = _Record(entity, {Transform: Transform()})
        return entity

    def get(self, entity_id: UUID) -> Entity:
        return self._records[entity_id].entity

    def entities(self) -> tuple[Entity, ...]:
        return tuple(record.entity for record in self._records.values())

    def add_component(self, entity_id: UUID, component: object) -> None:
        components = self._records[entity_id].components
        kind = type(component)
        if kind in components:
            raise ValueError(f"Entity {entity_id} already has {kind.__name__}")
        components[kind] = component

    def component(self, entity_id: UUID, kind: type[Component]) -> Component:
        return self._records[entity_id].components[kind]

    def components(self, entity_id: UUID) -> tuple[object, ...]:
        return tuple(self._records[entity_id].components.values())

    def set_component(self, entity_id: UUID, component: object) -> None:
        """Insert or replace one component of its exact type."""
        self._records[entity_id].components[type(component)] = component

    def remove_component(self, entity_id: UUID, kind: type) -> None:
        """Remove an optional component if present."""
        if kind is Transform:
            raise ValueError("Every entity requires a transform")
        self._records[entity_id].components.pop(kind, None)

    def set_transform(self, entity_id: UUID, transform: Transform) -> None:
        if not isinstance(transform, Transform):
            raise TypeError("transform must be a Transform")
        self._records[entity_id].components[Transform] = transform

    def remove(self, entity_id: UUID) -> None:
        if any(entity.parent == entity_id for entity in self.entities()):
            raise ValueError(f"Remove children of {entity_id} first")
        del self._records[entity_id]

    def clear(self) -> None:
        self._records.clear()
