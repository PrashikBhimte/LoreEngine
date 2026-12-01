"""Versioned presentation settings for authored story games."""

from dataclasses import asdict, dataclass
from pathlib import PurePosixPath
from uuid import UUID

from .formats import read_texture_image
from .project import _atomic_json, read_json
from .screen_layout import ScreenLayout, read_font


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
    notices: tuple[str, ...] = ()
    autosave: str = "off"
    opening_layout: ScreenLayout | None = None
    menu_layout: ScreenLayout | None = None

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
        for screen in SCREENS:
            field = f"{screen}_art"
            value = getattr(self, field)
            if value is not None and not isinstance(value, UUID):
                try:
                    object.__setattr__(self, field, UUID(value))
                except (ValueError, AttributeError, TypeError) as exc:
                    raise ValueError(f"{screen.capitalize()} artwork needs a texture asset ID.") from exc
        titles = {f"{screen}_title" for screen in (*SCREENS, "settings")}
        for field in (*sorted(titles), "opening_text", "menu_text", "loading_text", "settings_text",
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
        for layout in (self.opening_layout, self.menu_layout):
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
