"""Presentation and save-slot actions for a project story."""

from dataclasses import dataclass
from functools import partial
import logging
import os
from pathlib import Path

from loreengine.assets.paths import resolve_asset_path
from loreengine.assets.presentation import NOTICE_TYPES, Presentation
from loreengine.assets.project import Project
from loreengine.assets.screen_layout import read_font
from loreengine.narrative.storage import IncompatibleSave, LOAD_SLOTS, MANUAL_SLOTS, SLOT_LABELS, StorySlot
from loreengine.narrative.story import Story

from .menu import NativeMenu
from .preferences import PlayerPreferences, SettingsMenu
from .story_mode import load_slot, validate_room


LOG = logging.getLogger(__name__)
NOTICES_PER_PAGE = 4


@dataclass(frozen=True)
class MenuData:
    project: Project
    presentation: Presentation
    images: dict
    project_notices: dict
    shipped_notices: dict
    slot: StorySlot


def prepare_menus(project, slot, notice_root):
    presentation = Presentation.read(project)
    images, project_notices = presentation.resources(project)
    shipped = {}
    if notice_root is not None:
        root = Path(notice_root)
        for path in sorted(root.iterdir(), key=lambda path: path.name.casefold()):
            if path.suffix.lower() in NOTICE_TYPES:
                safe = resolve_asset_path(root, path.name)
                if safe.is_file():
                    shipped[path.name] = root
    return MenuData(project, presentation, images, project_notices, shipped, slot)


class StoryMenus:
    def __init__(self, game):
        self.game = game
        self.ui = NativeMenu(game.runtime)
        self.data = None
        self.back = None
        self.fonts = {}

    @property
    def presentation(self):
        return self.data.presentation

    def start(self, data):
        self.data = data
        self.init_settings()
        if self.presentation.opening_enabled:
            self.show(self.presentation.opening_title or data.project.name, self.presentation.opening_text,
                      [("Continue", self.main)], screen="opening", layout=self.presentation.opening_layout)
            LOG.info("Opened game opening")
        else:
            self.main()

    def show(self, title, body, actions, *, screen="menu", back=None, focus=0, layout=None):
        self.back = back
        paused = self.game.session is not None and self.game.session.paused
        art = self.data.images.get(screen) if self.data is not None and not paused else None
        fonts = []
        if layout is not None:
            actions = self.screen_actions().items()
            for font in (layout.font, *layout.fallback_fonts):
                if font is not None:
                    if font not in self.fonts:
                        self.fonts[font] = read_font(self.data.project.path(font, "font"))
                    fonts.append(self.fonts[font])
        self.ui.show(title, body, actions, art=art, over_scene=paused, focus=focus, layout=layout, fonts=fonts,
                     images=self.data.images)

    def screen_actions(self):
        return {"continue": self.main, "new_game": self.new_game, "load": self.load_screen, "about": self.about,
                "credits": self.credits, "licenses": self.licenses, "settings": self.settings.home,
                "quit": self.game.runtime.request_stop}

    def init_settings(self):
        defaults = self.data.project.settings
        self.settings = SettingsMenu(self, PlayerPreferences(self.data.slot.directory, defaults.play), defaults)
        self.settings.apply()

    def main(self):
        self.game.enter_main_menu()
        project, presentation = self.data.project, self.presentation
        title = presentation.menu_title or project.name
        body = "\n".join(line for line in (presentation.menu_text, f"Version {project.settings.version}") if line)
        self.show(title, body, [
            ("New Game", self.new_game), ("Load", self.load_screen), ("About", self.about),
            ("Credits", self.credits), ("Licenses", self.licenses), ("Settings", self.settings.home),
            ("Quit", self.game.runtime.request_stop),
        ], layout=presentation.menu_layout)
        LOG.info("Opened main menu")

    def new_game(self):
        slot = self.data.slot
        self.game.begin((Story(slot.graph), slot, None, False))

    def about(self):
        project = self.data.project
        settings = project.settings
        body = [project.name, f"Version {settings.version}"]
        body.extend(f"{label}: {value}" for label, value in
                    (("Developer", settings.developer), ("Publisher", settings.publisher)) if value)
        body.extend(value for value in (settings.description, self.presentation.about) if value)
        self.show("About", "\n\n".join(body), [("Back", self.main)], back=self.main)

    def credits(self):
        project = self.data.project
        content = [self.presentation.credits] if self.presentation.credits else []
        content.extend(f"{item.name} | {item.provenance.author} | {item.provenance.license}"
                       for item in project.assets.values())
        actions = []
        name = "asset-credits.json"
        if name in self.data.shipped_notices:
            root = self.data.shipped_notices[name]
            actions.append(("Open asset credits", partial(self.open_notice, root, name, self.credits)))
        self.show("Credits", "\n\n".join(content) or project.name, [*actions, ("Back", self.main)], back=self.main)

    def licenses(self, page=0):
        notices = [(name, self.data.project.root, f"notices/{name}") for name in self.data.project_notices]
        notices.extend((name, root, name) for name, root in self.data.shipped_notices.items())
        previous = partial(self.licenses, page - 1)
        again = partial(self.licenses, page)
        next_page = partial(self.licenses, page + 1)
        start = page * NOTICES_PER_PAGE
        end = start + NOTICES_PER_PAGE
        actions = [(name, partial(self.open_notice, root, relative, again))
                   for name, root, relative in notices[start:end]]
        if page:
            actions.append(("Previous notices", previous))
        if end < len(notices):
            actions.append(("More notices", next_page))
        self.show("Licenses", self.presentation.licenses, [*actions, ("Back", self.main)], back=self.main)

    def open_notice(self, root, name, back):
        try:
            path = resolve_asset_path(root, name)
            if path.suffix.lower() not in NOTICE_TYPES or not path.is_file():
                raise ValueError("Notice file is missing or unsupported.")
            os.startfile(str(path))
        except (AttributeError, OSError, ValueError) as exc:
            LOG.warning("Could not open notice %s: %s", name, exc)
            self.show("Could not open notice", f"{name}\n{exc}", [("Back", back)], back=back)

    def pause(self, message=""):
        self.game.hud._capture(False)
        self.game.hud.root.hide()
        self.show("Paused", message, [
            ("Resume", self.resume), ("Save", self.save_screen), ("Load", self.load_screen),
            ("Settings", self.settings.home), ("Return to Main Menu", self.main), ("Quit", self.game.runtime.request_stop),
        ], back=self.resume)

    def resume(self):
        self.game.session.set_paused(False)
        self.game.hud.root.show()
        self.ui.hide()
        self.back = None

    def pause_back(self):
        session = self.game.session
        if session.paused:
            self.escape()
        else:
            session.set_paused(True)
            self.pause()

    def escape(self):
        if self.ui.visible and self.back is not None:
            self.back()

    @staticmethod
    def slot_status(slot, slot_id):
        try:
            story, room, modified = slot.inspect(slot_id)
            validate_room(story, room, authored=True)
            chapter = " ".join(story.graph.chapters[story.chapter]["title"].split())
            if len(chapter) > 32:
                chapter = chapter[:29] + "..."
            return f"{chapter}\n{modified:%Y-%m-%d %H:%M:%S}", True
        except FileNotFoundError:
            return "Empty", False
        except IncompatibleSave:
            return "Incompatible save", False
        except (OSError, ValueError, OverflowError, RecursionError) as exc:
            LOG.warning("Could not inspect %s: %s", slot.path(slot_id=slot_id), exc)
            return "Corrupt or unreadable save", False

    def save_screen(self, message=""):
        slot = self.game.hud.slot
        actions = []
        for slot_id in MANUAL_SLOTS:
            status, _ = self.slot_status(slot, slot_id)
            actions.append((f"{SLOT_LABELS[slot_id]} | {status}", partial(self.select_save, slot_id)))
        self.show("Save Game", message, [*actions, ("Back", self.pause)], back=self.pause)

    def select_save(self, slot_id):
        slot = self.game.hud.slot
        if self.slot_status(slot, slot_id)[0] == "Empty":
            self.save(slot_id)
            return
        self.show("Overwrite Save", f"Replace the save in {SLOT_LABELS[slot_id]}?", [
            ("Cancel", self.save_screen), ("Overwrite", partial(self.save, slot_id)),
        ], back=self.save_screen)

    def save(self, slot_id):
        hud = self.game.hud
        if hud.save(slot_id=slot_id):
            self.save_screen(f"Saved to {SLOT_LABELS[slot_id]}.")
        else:
            self.save_screen(hud.notice or "Could not save before the chapter transition.")

    def load_screen(self, message=""):
        active = self.game.session is not None
        slot = self.game.hud.slot if active else self.data.slot
        back = self.pause if active else self.main
        actions = []
        for slot_id in LOAD_SLOTS:
            status, enabled = self.slot_status(slot, slot_id)
            action = partial(self.load, slot, slot_id) if enabled else None
            actions.append((f"{SLOT_LABELS[slot_id]} | {status}", action))
        self.show("Load Game", message, [*actions, ("Back", back)], back=back)

    def load(self, slot, slot_id):
        try:
            story, room = load_slot(slot, authored=True, slot_id=slot_id)
        except (OSError, ValueError, RecursionError) as exc:
            LOG.warning("Could not load %s: %s", slot.path(slot_id=slot_id), exc)
            self.load_screen(f"{SLOT_LABELS[slot_id]} could not be loaded.")
            return
        self.game.begin((story, slot, room, False))

    def failure(self, message):
        actions = [("Retry", self.game.retry)]
        back = None
        if self.data is not None:
            back = self.main
            actions.append(("Return to Main Menu", back))
        actions.append(("Quit", self.game.runtime.request_stop))
        self.show("Could not load game", message, actions, screen="loading", back=back)
