"""Validated Windows startup defaults and game metadata."""

from dataclasses import dataclass
import re


@dataclass(frozen=True, slots=True)
class ProjectSettings:
    version: str = "1.0.0"
    developer: str = ""
    publisher: str = ""
    description: str = ""
    width: int = 1024
    height: int = 720
    fullscreen: bool = False

    def __post_init__(self):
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

    @property
    def resolution(self):
        return self.width, self.height
