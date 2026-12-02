"""Versioned presentation settings for authored story games."""

from dataclasses import asdict, dataclass
from pathlib import PurePosixPath
from uuid import UUID

from .formats import read_texture_image
from .project import _atomic_json, read_json
from .screen_layout import ScreenLayout, read_font
from .screen_routes import ROUTES, validate_route


PRESENTATION = "presentation.json"
SCREENS = ("opening", "menu", "loading")
NOTICE_TYPES = {".txt", ".md", ".pdf", ".json"}


@dataclass(frozen=True, slots=True)
class Presentation:
    opening_enabled: bool = False
    opening_title: str = ""
    opening_text: str = ""
    opening_art: UUID | None = None
    menu_title: str = ""
    menu_text: str = ""
    menu_art: UUID | None = None
    loading_title: str = ""
    loading_text: str = ""
    loading_art: UUID | None = None
    about: str = ""
    credits: str = ""
    licenses: str = ""
    settings_title: str = ""
    settings_text: str = ""
    note_title: str = ""
    note_text: str = ""
    notices: tuple[str, ...] = ()
    autosave: str = "off"
    opening_layout: ScreenLayout | None = None
    menu_layout: ScreenLayout | None = None
    route_layouts: tuple = ()
    story_layouts: tuple = ()
    manual_slot_count: int = 3
    manual_slot_labels: tuple = ()

    def __post_init__(self):
        if type(self.opening_enabled) is not bool:
            raise ValueError("Opening enabled must be a boolean.")
        if self.autosave not in ("off", "chapter_entry"):
            raise ValueError("Choose Off or Chapter entry for autosave.")
        for screen in ("opening", "menu"):
            field = f"{screen}_layout"
            value = getattr(self, field)
            if value is not None:
                layout = value if isinstance(value, ScreenLayout) else ScreenLayout(**value)
                layout.require_actions(screen)
                object.__setattr__(self, field, layout)
        if not isinstance(self.route_layouts, (tuple, list)):
            raise ValueError("Invalid screen layouts.")
        routes = {}
        for key, value in self.route_layouts:
            if key not in ROUTES or key in routes:
                raise ValueError(f"Unknown or duplicate screen route: {key}")
            layout = value if isinstance(value, ScreenLayout) else ScreenLayout(**value)
            validate_route(key, layout)
            routes[key] = layout
        object.__setattr__(self, "route_layouts", tuple(routes.items()))
        from .story_screens import STORY_SCREENS, validate_story_layout
        if not isinstance(self.story_layouts, (tuple, list)):
            raise ValueError("Invalid story layouts.")
        story_layouts = {}
        for key, value in self.story_layouts:
            if key not in STORY_SCREENS or key in story_layouts:
                raise ValueError(f"Unknown or duplicate story screen: {key}")
            layout = value if isinstance(value, ScreenLayout) else ScreenLayout(**value)
            validate_story_layout(key, layout)
            story_layouts[key] = layout
        object.__setattr__(self, "story_layouts", tuple(story_layouts.items()))
        if type(self.manual_slot_count) is not int or not 1 <= self.manual_slot_count <= 12:
            raise ValueError("Choose between 1 and 12 numbered save slots.")
        labels = self.manual_slot_labels
        if not isinstance(labels, (list, tuple)) or len(labels) > 12 or any(
            not isinstance(label, str) or len(label) > 40 or any(ord(char) < 32 for char in label)
            for label in labels
        ):
            raise ValueError("Enter up to 12 short slot names, one per line.")
        object.__setattr__(self, "manual_slot_labels", tuple(labels))
        for screen in SCREENS:
            field = f"{screen}_art"
            value = getattr(self, field)
            if value is not None and not isinstance(value, UUID):
                try:
                    object.__setattr__(self, field, UUID(value))
                except (ValueError, AttributeError, TypeError) as exc:
                    raise ValueError(f"{screen.capitalize()} artwork needs a texture asset ID.") from exc
        titles = {f"{screen}_title" for screen in (*SCREENS, "settings", "note")}
        for field in (*sorted(titles), "opening_text", "menu_text", "loading_text", "settings_text", "note_text",
                      "about", "credits", "licenses"):
            value = getattr(self, field)
            limit = 80 if field in titles else 160 if field == "loading_text" else 2000
            if (not isinstance(value, str) or len(value) > limit or any(
                0xD800 <= ord(char) <= 0xDFFF or (ord(char) < 32 and (field in titles or char not in "\n\t"))
                for char in value
            ) or (field == "loading_text" and value.count("\n") > 2)):
                raise ValueError(f"{field.replace('_', ' ').capitalize()} must contain valid text up to {limit} characters.")
        if not isinstance(self.notices, (list, tuple)) or len(self.notices) > 32:
            raise ValueError("List up to 32 local notice filenames.")
        seen = set()
        for name in self.notices:
            if (not isinstance(name, str) or "/" in name or "\\" in name
                    or PurePosixPath(name).suffix.lower() not in NOTICE_TYPES or name.casefold() in seen):
                raise ValueError(f"Invalid or repeated notice filename: {name!r}")
            seen.add(name.casefold())
        object.__setattr__(self, "notices", tuple(self.notices))

    @classmethod
    def read(cls, project):
        try:
            document = read_json(project.resolve(PRESENTATION))
        except FileNotFoundError:
            return cls()
        except ValueError as exc:
            raise ValueError(f"Invalid {PRESENTATION}: {exc}") from exc
        if not isinstance(document, dict) or type(document.get("version")) is not int or document["version"] != 1:
            raise ValueError(f"Unsupported {PRESENTATION} version.")
        del document["version"]
        try:
            return cls(**document)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid {PRESENTATION}: {exc}") from exc

    def write(self, project):
        _atomic_json(project.resolve(PRESENTATION), {"version": 1, **asdict(self)})

    def resources(self, project, *, decode_art=True):
        images = {}
        decoded = {}
        for layout in (self.opening_layout, self.menu_layout, *(layout for _, layout in self.route_layouts),
                       *(layout for _, layout in self.story_layouts)):
            if layout is None:
                continue
            for font in (layout.font, *layout.fallback_fonts):
                if font is not None:
                    path = project.path(font, "font")
                    if decode_art:
                        read_font(path)
            for item in layout.widgets:
                if item.image is not None:
                    path = project.path(item.image, "texture")
                    if decode_art and item.image not in images:
                        images[item.image] = read_texture_image(path)
        for screen in SCREENS:
            value = getattr(self, f"{screen}_art")
            if value is None:
                continue
            try:
                if value not in decoded:
                    path = project.path(value, "texture")
                    decoded[value] = read_texture_image(path) if decode_art else None
                if decode_art:
                    images[screen] = decoded[value]
            except (OSError, ValueError) as exc:
                raise ValueError(f"{screen.capitalize()} artwork: {exc}") from exc
        notices = {}
        for name in self.notices:
            try:
                path = project.resolve(f"notices/{name}")
                if not path.is_file():
                    raise FileNotFoundError("file is missing")
                notices[name] = path
            except (OSError, ValueError) as exc:
                raise ValueError(f"Notice {name}: {exc}") from exc
        return images, notices
