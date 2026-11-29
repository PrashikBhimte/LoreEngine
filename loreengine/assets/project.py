"""Project manifest, local asset registry, and crash-safe scene writes."""

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import shutil
import tempfile
from uuid import UUID, uuid4
import wave

from panda3d.core import Filename, PNMImage

from loreengine.runtime.components import MaterialOverride, ModelAsset

from .codec import decode_scene, encode_scene
from .formats import KINDS, model_dependencies
from .paths import resolve_asset_path


MANIFEST = "project.json"
RECOVERY = "project.recovery.json"


def _encode_special(value):
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def _atomic_json(path: Path, document: dict) -> None:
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

    def __post_init__(self):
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


class Project:
    def __init__(self, root, scene_id, scene, records=()):
        self.root = Path(root).resolve()
        self.scene_id = scene_id
        self.scene = scene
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
    def create(cls, root, scene):
        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ValueError("choose an empty folder for the new project")
        project = cls(root, uuid4(), scene)
        project.save(scene)
        return project

    @classmethod
    def open(cls, root, *, recover=False):
        root = Path(root)
        filename = RECOVERY if recover else MANIFEST
        try:
            data = read_json(resolve_asset_path(root, filename))
            if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
                raise ValueError("unsupported project schema version")
            scene_id, scene = decode_scene(data["scene"])
            records = [
                AssetRecord(UUID(raw["id"]), raw["name"], raw["kind"], raw["path"], Provenance(**raw["provenance"]))
                for raw in data["assets"]
            ]
            project = cls(root, scene_id, scene, records)
            if recover:
                saved_scene_id = UUID(read_json(resolve_asset_path(root, MANIFEST))["scene"]["scene_id"])
                if saved_scene_id != scene_id:
                    raise ValueError("recovery file belongs to a different project")
            return project
        except (AttributeError, KeyError, TypeError, RecursionError) as exc:
            raise ValueError(f"malformed manifest: {filename}") from exc

    def resolve(self, relative):
        return resolve_asset_path(self.root, relative)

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

    def diagnostics(self, scene):
        messages = []
        for record in self.assets.values():
            try:
                path = self.path(record.id, record.kind)
                if record.kind == "model":
                    model_dependencies(path)
            except (OSError, ValueError) as exc:
                messages.append(str(exc))
        for entity in scene.entities():
            for component in scene.components(entity.id):
                reference = None
                if isinstance(component, ModelAsset):
                    reference = (component.asset_id, "model")
                elif isinstance(component, MaterialOverride) and component.texture_id is not None:
                    reference = (component.texture_id, "texture")
                if reference is not None:
                    record = self.assets.get(reference[0])
                    if record is None or record.kind != reference[1]:
                        messages.append(f"{entity.name}: unresolved {reference[1]} asset ID {reference[0]}")
        return messages

    def save(self, scene, *, recovery=False):
        _atomic_json(self.resolve(RECOVERY if recovery else MANIFEST), {
            "schema_version": 1, "scene": encode_scene(scene, self.scene_id),
            "assets": [asdict(record) for record in self.assets.values()],
        })
        if not recovery:
            self.scene = scene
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
        if kind not in {"model", "texture", "audio"}:
            raise ValueError("choose a GLB, glTF, PNG, JPEG, or WAV file")
        resources = ()
        if kind == "model":
            resources = model_dependencies(source)
        elif kind == "texture":
            if not PNMImage().read(Filename.fromOsSpecific(str(source))):
                raise ValueError("could not decode texture")
        else:
            with wave.open(str(source), "rb") as audio:
                if audio.getnframes() == 0:
                    raise ValueError("WAV file has no audio frames")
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
            bundle.rename(destination.parent)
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
