"""Validated Windows startup defaults and game metadata."""

from dataclasses import dataclass, field
from math import isfinite
import re
from string import ascii_lowercase


CONTROL_DEFAULTS = dict(forward="w", backward="s", left="a", right="d", interact="e", flashlight="f")
BINDABLE_KEYS = (*ascii_lowercase, "mouse1", "mouse2", "mouse3")


@dataclass(frozen=True, slots=True)
class PlayDefaults:
    master: float = 1.0
    music: float = 1.0
    effects: float = 1.0
    sensitivity: float = 0.15
    bindings: dict = field(default_factory=lambda: dict(CONTROL_DEFAULTS))

    def __post_init__(self):
        for bus in ("master", "music", "effects"):
            gain = getattr(self, bus)
            if type(gain) not in (int, float) or not 0 <= gain <= 1:
                raise ValueError(f"{bus.capitalize()} volume must be between 0 and 1.")
        if type(self.sensitivity) not in (int, float) or not 0.025 <= self.sensitivity <= 1:
            raise ValueError("Look sensitivity must be between 0.025 and 1.")
        if not isinstance(self.bindings, dict) or self.bindings.keys() != CONTROL_DEFAULTS.keys():
            raise ValueError("Every gameplay action needs a binding.")
        keys = tuple(self.bindings.values())
        if any(key not in BINDABLE_KEYS for key in keys) or len(set(keys)) != len(keys):
            raise ValueError("Use a different letter or mouse button for each gameplay action.")
        object.__setattr__(self, "bindings", dict(self.bindings))


@dataclass(frozen=True, slots=True)
class ProjectSettings:
    version: str = "1.0.0"
    developer: str = ""
    publisher: str = ""
    description: str = ""
    width: int = 1024
    height: int = 720
    fullscreen: bool = False
    play: PlayDefaults = field(default_factory=PlayDefaults)
    max_width: int = 3840
    max_height: int = 2160
    walk_speed: float = 3.7
    interaction_range: float = 2.4
    world_signs: bool = True
    render_pipeline: str = "legacy"
    exposure: float = 0.0
    shadow_quality: str = "off"

    def __post_init__(self):
        if isinstance(self.play, dict):
            try:
                object.__setattr__(self, "play", PlayDefaults(**self.play))
            except TypeError as exc:
                raise ValueError("Malformed gameplay defaults.") from exc
        if not isinstance(self.play, PlayDefaults):
            raise ValueError("Malformed gameplay defaults.")
        if (not isinstance(self.version, str) or len(self.version) > 64
                or not re.fullmatch(
                    r"[0-9]+(?:\.[0-9]+){1,3}(?:-[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?"
                    r"(?:\+[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*)?", self.version)):
            raise ValueError("Enter a game version such as 1.0.0 or 1.0.0-beta.")
        for label, value, limit in (
            ("Developer", self.developer, 120), ("Publisher", self.publisher, 120),
            ("Description", self.description, 2000),
        ):
            if (not isinstance(value, str) or len(value) > limit
                    or any((ord(char) < 32 and not (label == "Description" and char in "\n\t"))
                           or 0xD800 <= ord(char) <= 0xDFFF for char in value)):
                raise ValueError(f"{label} must contain valid text up to {limit} characters.")
        if (type(self.width) is not int or not 320 <= self.width <= 3840
                or type(self.height) is not int or not 240 <= self.height <= 2160):
            raise ValueError("Startup size must fit within 320×240 through 3840×2160.")
        if type(self.fullscreen) is not bool:
            raise ValueError("Fullscreen must be a boolean.")
        if (type(self.max_width) is not int or not 640 <= self.max_width <= 3840
                or type(self.max_height) is not int or not 480 <= self.max_height <= 2160):
            raise ValueError("Maximum resolution must fit within 640×480 through 3840×2160.")
        if (type(self.walk_speed) not in (int, float) or not isfinite(self.walk_speed)
                or not 0.5 <= self.walk_speed <= 12
                or type(self.interaction_range) not in (int, float) or not isfinite(self.interaction_range)
                or not 0.5 <= self.interaction_range <= 10
                or type(self.world_signs) is not bool):
            raise ValueError("Invalid movement, interaction range or world sign setting.")
        if self.render_pipeline not in ("legacy", "pbr"):
            raise ValueError("Rendering mode must be Legacy or PBR.")
        if type(self.exposure) not in (int, float) or not isfinite(self.exposure) or not -4 <= self.exposure <= 4:
            raise ValueError("Exposure must be between -4 and +4 stops.")
        if self.shadow_quality not in ("off", "low", "high"):
            raise ValueError("Shadow quality must be Off, Low or High.")

    @property
    def resolution(self):
        return self.width, self.height
