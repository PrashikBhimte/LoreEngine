"""Local project-name registry shared by editor sessions."""

from contextlib import contextmanager
import json
from pathlib import Path
from unicodedata import normalize

from PySide6.QtCore import QFile, QLockFile, QSettings, QStandardPaths

from loreengine.assets.project import MANIFEST, read_json, validate_project_name


CATALOG_KEY = "projects/catalog"


def name_key(name):
    return normalize("NFC", name).casefold()


class ProjectCatalog:
    def __init__(self, settings):
        self.settings = settings
        self.entries = {}

    @contextmanager
    def edit(self):
        if self.settings is None:
            yield
            return
        if self.settings.format() == QSettings.Format.IniFormat:
            lock_path = Path(self.settings.fileName() + ".catalog-lock")
        else:
            data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
            lock_path = Path(data) / "LoreEngine" / "Editor" / "catalog.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(lock_path))
        if not lock.tryLock(0):
            raise OSError("The project catalog is busy or unavailable. Try again.")
        try:
            self.settings.sync()
            if self.settings.status() != QSettings.Status.NoError:
                raise OSError("Could not read the editor project catalog.")
            try:
                entries = json.loads(self.settings.value(CATALOG_KEY, "{}", type=str))
                if not isinstance(entries, dict) or any(
                    not isinstance(entry, list) or len(entry) != 2
                    or not all(isinstance(field, str) for field in entry) for entry in entries.values()
                ):
                    raise ValueError("invalid catalog entries")
            except ValueError as exc:
                raise OSError("The editor project catalog is invalid.") from exc
            self.entries = entries
            yield
        finally:
            lock.unlock()

    def check(self, name, project_id=None):
        validate_project_name(name)
        for key, (registered, _) in self.entries.items():
            if key != str(project_id) and name_key(registered) == name_key(name):
                raise ValueError(f"A project named {registered!r} already exists in this editor catalog.")

    def untitled(self):
        used = {name_key(name) for name, _ in self.entries.values()}
        name = "Untitled"
        number = 2
        while name_key(name) in used:
            name = f"Untitled {number}"
            number += 1
        return name

    def check_location(self, project):
        entry = self.entries.get(str(project.project_id))
        if entry is None or Path(entry[1]) == project.root:
            return
        # A still-present copy of the same manifest is a duplicate, not a relocation.
        try:
            data = read_json(Path(entry[1]) / MANIFEST)
        except FileNotFoundError:
            return
        if not isinstance(data, dict):
            raise ValueError("The registered project manifest is invalid.")
        scene = data.get("scene")
        registered_id = data.get("project_id")
        if registered_id is None and isinstance(scene, dict):
            registered_id = scene.get("scene_id")
        if registered_id == str(project.project_id):
            raise ValueError("This project already exists at another location in the editor catalog.")

    def register(self, project):
        self._save(self.entries | {str(project.project_id): [project.name, str(project.root)]})

    def remove(self, project_id, expected, *, recycle=False):
        if self.entries.get(project_id) != expected:
            raise ValueError("The catalog entry changed. Reopen the catalog and try again.")
        if recycle:
            root = Path(expected[1])
            resolved = root.resolve(strict=True)
            if root != resolved or resolved.parent == resolved:
                raise ValueError("The registered project folder must be a regular directory.")
            if any(key != project_id and Path(entry[1]).resolve().is_relative_to(resolved)
                   for key, entry in self.entries.items()):
                raise ValueError("This folder contains another registered project.")
            manifest = resolved / MANIFEST
            if manifest.resolve(strict=True).parent != resolved:
                raise ValueError("The project manifest must be in the registered folder.")
            data = read_json(manifest)
            scene = data.get("scene") if isinstance(data, dict) else None
            if not isinstance(scene, dict) or data.get("project_id", scene.get("scene_id")) != project_id:
                raise ValueError("The folder no longer contains the registered project.")
            file = QFile(str(resolved))
            if not file.moveToTrash():
                raise OSError(f"Could not move the folder to the Recycle Bin: {file.errorString()}")
        self._save({key: entry for key, entry in self.entries.items() if key != project_id})

    def _save(self, entries):
        if self.settings is not None:
            self.settings.setValue(CATALOG_KEY, json.dumps(entries))
            self.settings.sync()
            if self.settings.status() != QSettings.Status.NoError:
                raise OSError("Could not save the editor project catalog.")
        self.entries = entries
