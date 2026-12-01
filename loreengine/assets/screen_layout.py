"""Project-owned opening and main menu layouts."""

from dataclasses import dataclass
from uuid import UUID

from panda3d.core import DynamicTextFont, Filename


ACTIONS = {
    "continue": "Continue", "new_game": "New Game", "load": "Load", "about": "About",
    "credits": "Credits", "licenses": "Licenses", "settings": "Settings", "quit": "Quit",
}


def color(value):
    if (not isinstance(value, (tuple, list)) or len(value) != 4
            or any(type(part) not in (int, float) or not 0 <= part <= 1 for part in value)):
        raise ValueError("Screen colors require four values from 0 through 1.")
    return tuple(value)


@dataclass(frozen=True, slots=True)
class Widget:
    id: UUID
    kind: str
    text: str
    x: float
    y: float
    width: float
    height: float
    size: float
    action: str = ""
    ink: tuple = (0.95, 0.96, 0.97, 1)
    fill: tuple = (0.13, 0.20, 0.23, 1)
    focus: tuple = (0.31, 0.27, 0.17, 1)

    def __post_init__(self):
        object.__setattr__(self, "id", UUID(str(self.id)))
        if self.kind not in ("title", "body", "label", "button"):
            raise ValueError("Unknown widget type.")
        if not isinstance(self.text, str) or len(self.text) > 2000 or any(
            (ord(char) < 32 and char != "\n") or 0xD800 <= ord(char) <= 0xDFFF for char in self.text
        ):
            raise ValueError("Widget text is invalid.")
        if (self.kind == "button" and self.action not in ACTIONS) or (self.kind != "button" and self.action):
            raise ValueError("Choose a valid button action.")
        for field in ("x", "y", "width", "height", "size"):
            value = getattr(self, field)
            minimum = 0 if field in ("x", "y") else 0.001
            if type(value) not in (float, int) or not minimum <= value <= 1:
                raise ValueError("Widget geometry must be within the canvas.")
        if self.x + self.width > 1.000001 or self.y + self.height > 1.000001:
            raise ValueError("Widget extends past the canvas.")
        for field in ("ink", "fill", "focus"):
            object.__setattr__(self, field, color(getattr(self, field)))


@dataclass(frozen=True, slots=True)
class ScreenLayout:
    widgets: tuple
    font: UUID | None = None
    background: tuple = (0.055, 0.085, 0.105, 1)

    def __post_init__(self):
        if not isinstance(self.widgets, (list, tuple)) or len(self.widgets) > 100:
            raise ValueError("Use up to 100 widgets per screen.")
        items = tuple(item if isinstance(item, Widget) else Widget(**item) for item in self.widgets)
        if len({item.id for item in items}) != len(items):
            raise ValueError("Widget IDs must be unique.")
        object.__setattr__(self, "widgets", items)
        object.__setattr__(self, "background", color(self.background))
        if self.font is not None:
            object.__setattr__(self, "font", UUID(str(self.font)))

    def require_actions(self, screen):
        actions = {item.action for item in self.widgets if item.kind == "button"}
        if screen == "opening" and "continue" not in actions:
            raise ValueError("Opening needs a Continue button.")
        if screen == "menu" and ("quit" not in actions or not actions.intersection(("new_game", "load"))):
            raise ValueError("Main menu needs Quit and either New Game or Load.")


def read_font(path):
    font = DynamicTextFont(Filename.fromOsSpecific(str(path.resolve())))
    if not font.isValid():
        raise ValueError(f"Could not read font {path.name}.")
    return font
