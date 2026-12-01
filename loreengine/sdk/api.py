"""Public types for trusted gameplay scripts."""

from dataclasses import dataclass
from math import isfinite
from uuid import UUID

from loreengine.runtime.scene import Transform


class Exposed:
    def __init__(self, default, *, minimum=None, maximum=None):
        self.default = default
        self.kind = type(default)
        self.minimum = minimum
        self.maximum = maximum
        if self.kind not in (bool, int, float, str):
            raise TypeError("exposed values support bool, int, float and str")
        for bound in (minimum, maximum):
            if bound is not None and (
                self.kind not in (int, float) or type(bound) not in (int, float)
                or (type(bound) is float and not isfinite(bound))
            ):
                raise ValueError("exposed bounds require finite numbers")
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("minimum must be at most maximum")
        self.validate(default)

    def __set_name__(self, owner, name):
        self.name = name

    def validate(self, value):
        if self.kind is float and type(value) in (int, float):
            try:
                value = float(value)
            except OverflowError as exc:
                raise ValueError("expected a finite number") from exc
        if type(value) is not self.kind:
            raise TypeError(f"expected {self.kind.__name__}")
        if self.kind in (int, float):
            if self.kind is float and not isfinite(value):
                raise ValueError("expected a finite number")
            if self.minimum is not None and value < self.minimum:
                raise ValueError(f"value must be at least {self.minimum}")
            if self.maximum is not None and value > self.maximum:
                raise ValueError(f"value must be at most {self.maximum}")
        return value

    def __get__(self, instance, owner):
        if instance is None:
            return self
        return instance.__dict__.get(self.name, self.default)

    def __set__(self, instance, value):
        instance.__dict__[self.name] = self.validate(value)


def exposed(default, *, minimum=None, maximum=None):
    """Declare a scalar property that can be overridden in the editor."""
    return Exposed(default, minimum=minimum, maximum=maximum)


class Behaviour:
    """Subclass Script and override the lifecycle callbacks you need."""

    def on_start(self, context: "Context"):
        pass

    def on_update(self, seconds: float):
        pass

    def on_stop(self):
        pass

    def on_interact(self, context: "Context"):
        pass

    def on_collision_enter(self, contact: "Contact"):
        pass

    def on_collision_exit(self, contact: "Contact"):
        pass

    def on_trigger_enter(self, contact: "Contact"):
        pass

    def on_trigger_exit(self, contact: "Contact"):
        pass


@dataclass(frozen=True, slots=True)
class Entity:
    id: UUID
    name: str
    _context: "Context"

    @property
    def transform(self) -> Transform:
        return self._context._runtime.script_transform(self.id)

    def set_transform(self, pose: Transform):
        self._context._runtime.set_script_transform(self.id, pose)

    def rotate(self, heading=0.0, pitch=0.0, roll=0.0):
        self._context._runtime.rotate_entity(self.id, heading, pitch, roll)

    @property
    def velocity(self) -> tuple[float, float, float]:
        return self._context._runtime.script_velocity(self.id)

    def apply_impulse(self, impulse: tuple[float, float, float]):
        self._context._runtime.script_impulse(self.id, impulse)

    def set_light_color(self, color: tuple[float, float, float, float]):
        self._context._runtime.script_light(self.id, color)


@dataclass(frozen=True, slots=True)
class Contact:
    other: Entity


class Context:
    """Services bound to one behaviour instance and one play session."""

    def __init__(self, session, owner, runtime, entity_id):
        self._session = session
        self._owner = owner
        self._host = runtime
        self.entity = self.get(entity_id)

    @property
    def _runtime(self):
        self._session.require_open()
        return self._host

    def get(self, entity_id: UUID) -> Entity:
        return Entity(entity_id, self._runtime.script_name(entity_id), self)

    def find(self, name: str) -> Entity | None:
        entity_id = self._runtime.script_find(name)
        return self.get(entity_id) if entity_id is not None else None

    def action(self, name: str) -> bool:
        return self._runtime.input.active(name)

    def play_audio(self, asset_id: UUID):
        self._runtime.script_audio(asset_id)

    def play_music(self, asset_id: UUID, *, loop: bool = True):
        self._runtime.play_music(asset_id, loop=loop)

    def stop_music(self):
        self._runtime.stop_music()

    def set_audio_gain(self, bus: str, gain: float):
        self._runtime.set_audio_gain(bus, gain)

    def get_audio_gain(self, bus: str) -> float:
        return self._runtime.get_audio_gain(bus)

    def has_item(self, item: str) -> bool:
        game = getattr(self._runtime, "gameplay", None)
        return game is not None and item in game.inventory

    def open_door(self):
        game = getattr(self._runtime, "gameplay", None)
        if game is None:
            raise RuntimeError("open_door requires first-person room play")
        game.open_scripted_door(self.entity.id)

    def notify(self, message: str):
        game = getattr(self._runtime, "gameplay", None)
        if game is not None:
            game.notify(str(message)[:180])

    def emit(self, name: str, payload=None):
        self._session.emit(name, payload)

    def subscribe(self, name: str, callback):
        """Subscribe to an event and return a function that unsubscribes."""
        return self._session.subscribe(self._owner, name, callback)

    def after(self, seconds: float, callback):
        """Schedule a one-shot simulation timer and return its cancel function."""
        return self._session.after(self._owner, seconds, callback)
