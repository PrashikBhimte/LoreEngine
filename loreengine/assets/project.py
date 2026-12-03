"""Project manifest, local asset registry, and crash-safe scene writes."""

from dataclasses import asdict, dataclass, replace
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from time import sleep
from uuid import UUID, uuid4

from loreengine.runtime.components import LodModels, MaterialOverride, ModelAsset
from loreengine.runtime.scene import Scene

from .codec import decode_scene, encode_scene
from .formats import KINDS, model_dependencies, read_texture_image
from .paths import resolve_asset_path
from .settings import ProjectSettings
from .screen_layout import read_font
from .wav import read_pcm


MANIFEST = "project.json"
RECOVERY = "project.recovery.json"
RESERVED_NAME = re.compile(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]", re.IGNORECASE)


def validate_project_name(name):
    if not isinstance(name, str) or not name or name != name.strip() or name.endswith("."):
        raise ValueError("Enter a project name without leading or trailing whitespace or a trailing dot.")
    if any(ord(char) < 32 or char in '<>:"/\\|?*' for char in name):
        raise ValueError("The project name contains characters Windows does not allow in filenames.")
    if RESERVED_NAME.fullmatch(name.split(".", 1)[0].rstrip()):
        raise ValueError("The project name is reserved by Windows.")
    try:
        length = len(name.encode("utf-16-le")) // 2
    except UnicodeEncodeError as exc:
        raise ValueError("The project name contains invalid Unicode.") from exc
    if length > 80:
        raise ValueError("The project name must fit within 80 UTF-16 code units.")
    return name


def suggest_project_name(root):
    try:
        return validate_project_name(root.name)
    except ValueError:
        return "Untitled"


def _encode_special(value):
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def _atomic_json(path: Path, document: dict, *, preserve_times=False) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent, prefix=".save-", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(document, stream, default=_encode_special, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        if preserve_times:
            stat = path.stat()
            os.utime(temporary, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON key: {name}")
        result[name] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)


@dataclass(frozen=True, slots=True)
class Provenance:
    author: str
    source: str
    license: str
    rights: str
    reusable: bool = False

    def __post_init__(self):
        if type(self.reusable) is not bool:
            raise ValueError("reusable redistribution permission must be a boolean")
        for value in (self.author, self.source, self.license, self.rights):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("asset provenance requires author, source, license and rights notes")


@dataclass(frozen=True, slots=True)
class AssetRecord:
    id: UUID
    name: str
    kind: str
    path: str
    provenance: Provenance


@dataclass(frozen=True, slots=True)
class SceneAsset:
    id: UUID
    name: str
    scene: Scene


class Project:
    def __init__(self, root, scene_id, scene, records=(), *, name=None, project_id=None, settings=None,
                 scene_name="Main", additional_scenes=(), startup_scene_id=None):
        self.root = Path(root).resolve()
        self.scene_id = scene_id
        self._project_id = project_id if project_id is not None else scene_id
        self._name = validate_project_name(name) if name is not None else suggest_project_name(self.root)
        self.legacy = False
        self.settings = ProjectSettings() if settings is None else settings
        self._saved_settings = self.settings
        self.scene = scene
        self.scenes = {}
        for item in (SceneAsset(scene_id, scene_name, scene), *additional_scenes):
            self.add_scene(item.name, item.scene, scene_id=item.id)
        self.has_scene_catalog = startup_scene_id is not None or len(self.scenes) > 1 or scene_name != "Main"
        self.startup_scene_id = scene_id if startup_scene_id is None else startup_scene_id
        if self.startup_scene_id not in self.scenes:
            raise ValueError(f"Unknown startup scene: {self.startup_scene_id}")
        self._saved_scenes = None
        self.assets = {}
        paths = set()
        for record in records:
            path = self.resolve(record.path)
            if record.id in self.assets or record.path.casefold() in paths:
                raise ValueError(f"duplicate asset ID or path: {record.id}")
            if (record.kind != KINDS.get(path.suffix.lower()) or record.kind not in KINDS.values()
                    or not record.path.startswith("assets/") or not isinstance(record.name, str)):
                raise ValueError(f"invalid asset record: {record.path}")
            paths.add(record.path.casefold())
            self.assets[record.id] = record

    @classmethod
    def create(cls, root, scene, *, name=None, settings=None):
        if name is not None:
            validate_project_name(name)
        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ValueError("choose an empty folder for the new project")
        project = cls(root, uuid4(), scene, name=name, project_id=uuid4(), settings=settings)
        project.save(scene)
        return project

    @classmethod
    def open(cls, root, *, recover=False):
        root = Path(root)
        filename = RECOVERY if recover else MANIFEST
        try:
            data = read_json(resolve_asset_path(root, filename))
            if (not isinstance(data, dict) or type(data.get("schema_version")) is not int
                    or data["schema_version"] not in (1, 2, 3)):
                raise ValueError("unsupported project schema version")
            scene_id, scene = decode_scene(data["scene"])
            records = [
                AssetRecord(UUID(raw["id"]), raw["name"], raw["kind"], raw["path"], Provenance(**raw["provenance"]))
                for raw in data["assets"]
            ]
            name, project_id = cls._identity(data, scene_id)
            legacy = data["schema_version"] == 1
            if recover:
                saved = read_json(resolve_asset_path(root, MANIFEST))
                saved_scene_id = UUID(saved["scene"]["scene_id"])
                saved_name, saved_project_id = cls._identity(saved, saved_scene_id)
                if saved_scene_id != scene_id or (not legacy and project_id != saved_project_id):
                    raise ValueError("recovery file belongs to a different project")
                name, project_id, legacy = saved_name, saved_project_id, saved["schema_version"] == 1
            settings = cls._read_settings(saved if recover and "settings" not in data else data)
            catalog = data.get("scene_catalog")
            extra, scene_name, startup = [], "Main", None
            if data["schema_version"] == 3:
                if not isinstance(catalog, dict) or not isinstance(catalog.get("additional"), list):
                    raise ValueError("malformed scene catalog")
                scene_name = catalog["primary_name"]
                startup = UUID(catalog["startup"])
                for item in catalog["additional"]:
                    extra_id, extra_scene = decode_scene(item["scene"])
                    extra.append(SceneAsset(extra_id, item["name"], extra_scene))
            project = cls(root, scene_id, scene, records, name=name, project_id=project_id, settings=settings,
                          scene_name=scene_name, additional_scenes=extra, startup_scene_id=startup)
            project._saved_scenes = cls._scene_revision(saved if recover else data)
            if recover:
                project._saved_settings = cls._read_settings(saved)
            project.legacy = legacy
            return project
        except (AttributeError, KeyError, TypeError, RecursionError) as exc:
            raise ValueError(f"malformed manifest: {filename}") from exc

    @staticmethod
    def _identity(data, scene_id):
        if type(data.get("schema_version")) is not int or data["schema_version"] not in (1, 2, 3):
            raise ValueError("unsupported project schema version")
        if data["schema_version"] == 1:
            return None, scene_id
        return validate_project_name(data["name"]), UUID(data["project_id"])

    @property
    def project_id(self):
        return self._project_id

    @property
    def name(self):
        return self._name

    @property
    def settings(self):
        return self._settings

    @settings.setter
    def settings(self, value):
        if not isinstance(value, ProjectSettings):
            raise TypeError("project settings must be a ProjectSettings value")
        self._settings = value

    @staticmethod
    def _read_settings(data):
        try:
            return ProjectSettings(**data.get("settings", {}))
        except TypeError as exc:
            raise ValueError("Malformed project settings.") from exc

    def _saved_manifest(self, manifest):
        data = read_json(manifest)
        try:
            scene_id = UUID(data["scene"]["scene_id"])
            name, project_id = self._identity(data, scene_id)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise ValueError("Could not read the saved project identity.") from exc
        if project_id != self.project_id or scene_id != self.scene_id:
            raise ValueError("Project identity changed on disk. Reopen the project.")
        return data, name

    def refresh_identity(self):
        _, name = self._saved_manifest(self.resolve(MANIFEST))
        self.legacy = name is None
        if name is not None:
            self._name = name

    def rename(self, name):
        name = validate_project_name(name)
        manifest = self.resolve(MANIFEST)
        data, _ = self._saved_manifest(manifest)
        _atomic_json(manifest, data | {"schema_version": max(2, data["schema_version"]),
                                      "project_id": self.project_id, "name": name},
                     preserve_times=True)
        self._name = name
        self.legacy = False

    def resolve(self, relative):
        return resolve_asset_path(self.root, relative)

    def add_scene(self, name, scene, *, scene_id=None):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            raise ValueError("Enter a scene name between 1 and 80 characters.")
        name = name.strip()
        scene_id = uuid4() if scene_id is None else scene_id
        if scene_id in self.scenes or any(item.name.casefold() == name.casefold() for item in self.scenes.values()):
            raise ValueError(f"Duplicate scene name or ID: {name}")
        self.scenes[scene_id] = SceneAsset(scene_id, name, scene)
        self.has_scene_catalog = True
        return scene_id

    @property
    def startup_scene(self):
        return self.scenes[self.startup_scene_id].scene

    @staticmethod
    def _scene_revision(data):
        return json.dumps((data["scene"], data.get("scene_catalog")), default=_encode_special, sort_keys=True)

    def path(self, asset_id, kind):
        record = self.assets.get(asset_id)
        if record is None:
            raise ValueError(f"unknown {kind} asset ID: {asset_id}")
        if record.kind != kind:
            raise ValueError(f"{record.name} is a {record.kind}, expected {kind}")
        path = self.resolve(record.path)
        if not path.is_file():
            raise FileNotFoundError(f"missing {kind} asset: {record.name} ({record.path})")
        return path

    def model_report(self, asset_id):
        from .analysis import analyze_model

        return analyze_model(self.path(asset_id, "model"))

    def diagnostics(self, scene):
        messages = []
        for record in self.assets.values():
            try:
                path = self.path(record.id, record.kind)
                if record.kind == "model":
                    model_dependencies(path)
            except (OSError, ValueError) as exc:
                messages.append(str(exc))
        return messages + self.scene_diagnostics(scene, check_files=False)

    def scene_diagnostics(self, scene, *, check_files=True):
        messages = []
        checked = set()
        for entity in scene.entities():
            components = scene.components(entity.id)
            primary = next((item for item in components if isinstance(item, ModelAsset)), None)
            for component in components:
                references = []
                if isinstance(component, ModelAsset):
                    references.append((component.asset_id, "model"))
                elif isinstance(component, LodModels):
                    if primary is None:
                        messages.append(f"{entity.name}: LOD requires a primary model")
                    elif primary.asset_id in component.asset_ids:
                        messages.append(f"{entity.name}: LOD assets must differ from the primary model")
                    references.extend((asset_id, "model") for asset_id in component.asset_ids)
                elif isinstance(component, MaterialOverride) and component.texture_id is not None:
                    references.append((component.texture_id, "texture"))
                for reference in references:
                    record = self.assets.get(reference[0])
                    if record is None or record.kind != reference[1]:
                        messages.append(f"{entity.name}: unresolved {reference[1]} asset ID {reference[0]}")
                    elif check_files and reference not in checked:
                        checked.add(reference)
                        try:
                            path = self.path(*reference)
                            if record.kind == "model":
                                model_dependencies(path)
                            else:
                                read_texture_image(path)
                        except (OSError, ValueError) as exc:
                            messages.append(f"{entity.name}: {exc}")
        return messages

    def save(self, scene, *, recovery=False, scene_id=None):
        # Preserve metadata changes made by another editor session.
        manifest = self.resolve(MANIFEST)
        settings = self.settings
        if manifest.is_file():
            data, name = self._saved_manifest(manifest)
            if self._scene_revision(data) != self._saved_scenes:
                raise ValueError("Scenes changed on disk. Reopen the project before saving.")
            self.legacy = name is None
            if name is not None:
                self._name = name
            saved = self._read_settings(data)
            if settings == self._saved_settings:
                settings = saved
            elif saved not in (self._saved_settings, settings):
                raise ValueError("Project settings changed on disk. Reopen the project before editing them.")
        scene_id = self.scene_id if scene_id is None else scene_id
        scenes = self.scenes | {scene_id: replace(self.scenes[scene_id], scene=scene)}
        data = {
            "schema_version": 2, "name": self.name, "project_id": self.project_id,
            "settings": asdict(settings),
            "scene": encode_scene(scenes[self.scene_id].scene, self.scene_id),
            "assets": [asdict(record) for record in self.assets.values()],
        }
        if self.has_scene_catalog or self.startup_scene_id != self.scene_id:
            if self.startup_scene_id not in scenes:
                raise ValueError(f"Unknown startup scene: {self.startup_scene_id}")
            data["schema_version"] = 3
            data["scene_catalog"] = {
                "primary_name": scenes[self.scene_id].name, "startup": str(self.startup_scene_id),
                "additional": [{"name": item.name, "scene": encode_scene(item.scene, item.id)}
                               for item in scenes.values() if item.id != self.scene_id],
            }
        revision = self._scene_revision(data)
        _atomic_json(self.resolve(RECOVERY if recovery else MANIFEST), data)
        if not recovery:
            self.legacy = False
            self.settings = self._saved_settings = settings
            self.scenes = scenes
            self.scene = scenes[self.scene_id].scene
            self._saved_scenes = revision
            self.discard_recovery()

    def recovery_available(self):
        recovery = self.resolve(RECOVERY)
        saved = self.resolve(MANIFEST)
        return recovery.is_file() and (not saved.is_file() or recovery.stat().st_mtime_ns >= saved.stat().st_mtime_ns)

    def discard_recovery(self):
        # Unlink the directory entry, never the resolved target of a link.
        (self.root / RECOVERY).unlink(missing_ok=True)

    def import_asset(self, source, provenance):
        source = Path(source)
        kind = KINDS.get(source.suffix.lower())
        if kind not in {"model", "texture", "audio", "font"}:
            raise ValueError("choose a GLB, glTF, PNG, JPEG, WAV, TTF or OTF file")
        resources = ()
        if kind == "model":
            resources = model_dependencies(source)
        elif kind == "texture":
            read_texture_image(source)
        elif kind == "font":
            read_font(source)
        asset_id = uuid4()
        record = self._record(asset_id, source.stem, kind, source.name, provenance)
        destination = self.resolve(record.path)
        assets_dir = self.resolve("assets")
        assets_dir.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=assets_dir, prefix=".import-") as temporary:
            staging = Path(temporary)
            bundle = staging / "bundle"
            bundle.mkdir()
            shutil.copyfile(source, bundle / source.name)
            for relative, resource in resources:
                portable = resolve_asset_path(bundle, relative)
                if portable == bundle / source.name:
                    raise ValueError("model references itself as a resource")
                portable.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(resource, portable)
            if kind == "model":
                from gltf import load_model

                copied_model = bundle / source.name
                model_dependencies(copied_model)
                load_model(str(copied_model))
            elif kind == "audio":
                read_pcm(bundle / source.name, validate_only=True)
            for delay in (0.1, 0.25, 0.5, 1.0, None):
                try:
                    bundle.rename(destination.parent)
                    break
                except OSError as exc:
                    if getattr(exc, "winerror", None) not in {5, 32, 33} or delay is None:
                        raise
                    sleep(delay)
        self.assets[asset_id] = record
        return record

    def add_prefab(self, name, scene, provenance):
        asset_id = uuid4()
        record = self._record(asset_id, name, "prefab", "entity.prefab", provenance)
        path = self.resolve(record.path)
        path.parent.mkdir(parents=True)
        _atomic_json(path, encode_scene(scene, asset_id))
        self.assets[asset_id] = record
        return record

    @staticmethod
    def _record(asset_id, name, kind, filename, provenance):
        return AssetRecord(asset_id, name, kind, f"assets/{asset_id}/{filename}", provenance)
