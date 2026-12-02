"""Project-owned opening and main menu layouts."""

from collections import defaultdict
from dataclasses import dataclass, replace
from uuid import UUID

from panda3d.core import DynamicTextFont, Filename

from .screen_routes import ROUTES


ACTIONS = {
    "continue": "Continue", "new_game": "New Game", "load": "Load", "about": "About",
    "credits": "Credits", "licenses": "Licenses", "settings": "Settings", "quit": "Quit",
}
ACTIONS.update({action: action.replace("_", " ").title() for _, actions, _ in ROUTES.values()
                for action in actions if action not in ACTIONS})
ACTIONS.update({f"script_{number}": f"Script Action {number}" for number in range(1, 5)})
WIDGETS = ("title", "body", "label", "button", "container", "image", "slider", "dropdown", "toggle",
           "key_capture", "progress", "scroll", "list", "action_list")
ANCHORS = ("proportional", "left", "center", "right", "stretch")


@dataclass(frozen=True, slots=True)
class WidgetStyle:
    ink: tuple
    fill: tuple
    focus: tuple
    size: float

    def __post_init__(self):
        for field in ("ink", "fill", "focus"):
            object.__setattr__(self, field, color(getattr(self, field)))
        if type(self.size) not in (int, float) or not 0.001 <= self.size <= 1:
            raise ValueError("Invalid style text size.")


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
    parent: UUID | None = None
    style: str = ""
    anchor: str = "proportional"
    flow: str = "free"
    padding: float = 0
    image: UUID | None = None
    channel: str = ""
    value: float = 0
    options: tuple = ()

    def __post_init__(self):
        object.__setattr__(self, "id", UUID(str(self.id)))
        if self.kind not in WIDGETS:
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
        for field in ("parent", "image"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, UUID(str(value)))
        if self.anchor not in ANCHORS or self.flow not in ("free", "row", "column"):
            raise ValueError("Invalid anchor or container flow.")
        if (type(self.padding) not in (int, float) or not 0 <= self.padding < 0.5
                or type(self.value) not in (int, float) or not 0 <= self.value <= 1):
            raise ValueError("Padding or initial value is outside its range.")
        if any(not isinstance(text, str) or len(text) > 80 for text in (self.channel, self.style)):
            raise ValueError("Channel and style names must be short text.")
        if (not isinstance(self.options, (tuple, list)) or len(self.options) > 100
                or any(not isinstance(text, str) or not text.strip() or len(text) > 160
                       or any(ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF for char in text)
                       for text in self.options)):
            raise ValueError("Options and rows must be short, nonempty text.")
        object.__setattr__(self, "options", tuple(self.options))
        if self.kind == "dropdown" and not self.options and self.channel != "display.resolution":
            raise ValueError("A dropdown needs at least one option.")
        if self.kind == "image" and self.image is None:
            raise ValueError("Choose an image asset.")


@dataclass(frozen=True, slots=True)
class ScreenLayout:
    widgets: tuple
    font: UUID | None = None
    background: tuple = (0.055, 0.085, 0.105, 1)
    styles: tuple = ()
    fallback_fonts: tuple = ()
    responsive: bool = False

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
        if type(self.responsive) is not bool:
            raise ValueError("Responsive must be a boolean.")
        if not isinstance(self.styles, (tuple, list)) or len(self.styles) > 32:
            raise ValueError("Use up to 32 named styles.")
        styles = {}
        for name, style in self.styles:
            if not isinstance(name, str) or not name.strip() or len(name) > 80 or name in styles:
                raise ValueError("Each style needs a unique name.")
            styles[name] = style if isinstance(style, WidgetStyle) else WidgetStyle(**style)
        object.__setattr__(self, "styles", tuple(styles.items()))
        if not isinstance(self.fallback_fonts, (tuple, list)) or len(self.fallback_fonts) > 4:
            raise ValueError("Use up to four fallback fonts.")
        object.__setattr__(self, "fallback_fonts", tuple(UUID(str(value)) for value in self.fallback_fonts))
        by_id = {item.id: item for item in items}
        channels = {}
        for item in items:
            if item.style and item.style not in styles:
                raise ValueError(f"Unknown widget style: {item.style}")
            visited = {item.id}
            parent = item.parent
            while parent is not None:
                if parent in visited or parent not in by_id or by_id[parent].kind != "container":
                    raise ValueError("Widget parents must be acyclic containers in the same screen.")
                visited.add(parent)
                parent = by_id[parent].parent
            if item.channel and item.kind in ("slider", "progress", "toggle", "dropdown", "key_capture"):
                kind = {"progress": "slider", "toggle": "slider"}.get(item.kind, item.kind)
                if channels.setdefault(item.channel, kind) != kind:
                    raise ValueError("Widgets on a channel must use compatible values.")

    def require_actions(self, screen):
        actions = {item.action for item in self.widgets if item.kind == "button"}
        allowed = {"continue", "new_game", "load", "about", "credits", "licenses", "settings", "quit"}
        if not actions.issubset(allowed) or any(item.kind == "action_list" for item in self.widgets):
            raise ValueError("The opening and main menu only accept their navigation actions.")
        if any(item.channel.startswith(("settings.", "display.", "loading.")) for item in self.widgets):
            raise ValueError("Use a Game Screens layout for live settings, display or loading values.")
        if screen == "opening" and "continue" not in actions:
            raise ValueError("Opening needs a Continue button.")
        if screen == "menu" and ("quit" not in actions or not actions.intersection(("new_game", "load"))):
            raise ValueError("Main menu needs Quit and either New Game or Load.")

    def resolve(self, aspect):
        """Return styled widgets and their bounds, keeping authored layer order."""
        styles = dict(self.styles)
        children = defaultdict(list)
        for item in self.widgets:
            children[item.parent].append(item)
        bounds = {}

        def place(parent, rect):
            px, py, pw, ph = rect
            group = children[parent.id if parent else None]
            padding = parent.padding if parent else 0
            px, py, pw, ph = px + pw * padding, py + ph * padding, pw * (1 - 2 * padding), ph * (1 - 2 * padding)
            for index, item in enumerate(group):
                x, y, width, height = item.x, item.y, item.width, item.height
                flow = parent.flow if parent else "free"
                if flow == "row":
                    x, width = index / len(group), 1 / len(group)
                elif flow == "column":
                    y, height = index / len(group), 1 / len(group)
                if self.responsive and flow != "row" and item.anchor != "proportional":
                    if item.anchor == "stretch":
                        x, width = min(x, 0.45), 1 - 2 * min(x, 0.45)
                    else:
                        width = min(1, width * (16 / 9) / max(aspect, 0.1))
                        x = {"left": min(x, 1 - width), "center": (1 - width) / 2,
                             "right": max(0, 1 - width - (1 - item.x - item.width))}[item.anchor]
                child = px + x * pw, py + y * ph, width * pw, height * ph
                bounds[item.id] = child
                if item.kind == "container":
                    place(item, child)

        place(None, (0, 0, 1, 1))
        return tuple((replace(item, **{field: getattr(styles[item.style], field)
                                      for field in ("ink", "fill", "focus", "size")}) if item.style else item,
                      bounds[item.id]) for item in self.widgets)


def read_font(path):
    font = DynamicTextFont(Filename.fromOsSpecific(str(path.resolve())))
    if not font.isValid():
        raise ValueError(f"Could not read font {path.name}.")
    return font
