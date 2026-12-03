"""Portable prefab directories with verified dependencies and reuse permissions."""

from dataclasses import asdict, replace
from hashlib import file_digest
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from time import sleep
from uuid import uuid4

from loreengine.runtime.components import LodModels, MaterialOverride, ModelAsset, ScriptBinding
from loreengine.sdk.source import read_source

from .codec import decode_scene
from .formats import model_dependencies
from .paths import resolve_asset_path
from .project import Project, Provenance, _atomic_json, read_json


MANIFEST = "prefab-package.json"
UUID_LITERAL = re.compile(r"(?i)\b[0-9a-f]{8}(?:-?[0-9a-f]{4}){3}-?[0-9a-f]{12}\b")


def _rename_transient(source, destination):
    """Allow Windows scanners a bounded interval to release a newly staged directory."""
    for delay in (0.1, 0.25, 0.5, 1.0, 2.0, 3.0, None):
        try:
            source.rename(destination)
            return
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33} or delay is None:
                raise
            sleep(delay)


def prefab_dependencies(scene):
    if sum(entity.parent is None for entity in scene.entities()) != 1:
        raise ValueError("A prefab must have exactly one root.")
    assets = {}
    scripts = set()
    for entity in scene.entities():
        for item in scene.components(entity.id):
            if isinstance(item, ModelAsset):
                references = ((item.asset_id, "model"),)
            elif isinstance(item, LodModels):
                references = tuple((asset_id, "model") for asset_id in item.asset_ids)
            elif isinstance(item, MaterialOverride) and item.texture_id is not None:
                references = ((item.texture_id, "texture"),)
            else:
                if isinstance(item, ScriptBinding):
                    scripts.add(item.path)
                continue
            for asset_id, kind in references:
                if assets.setdefault(asset_id, kind) != kind:
                    raise ValueError("Prefab uses the same asset ID for incompatible asset types.")
    return assets, sorted(scripts)


def check_scripts(project, paths):
    sources = [read_source(project, path) for path in paths]
    for source in sources:
        if UUID_LITERAL.search(source.text):
            raise ValueError(f"{source.relative}: fixed UUID references cannot be remapped in a reusable prefab.")
    return sources


def _digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _asset_files(path, kind):
    return [path] + ([resource for _, resource in model_dependencies(path)] if kind == "model" else [])


def export_prefab(project, asset_id, destination, *, script_provenance=None):
    record = project.assets[asset_id]
    prefab_path = project.path(asset_id, "prefab")
    _, scene = decode_scene(read_json(prefab_path))
    dependencies, scripts = prefab_dependencies(scene)
    sources = check_scripts(project, scripts)
    if sources and (script_provenance is None or not script_provenance.reusable):
        raise ValueError("Provide redistribution permission and provenance for the attached scripts.")
    destination = Path(destination).resolve()
    if destination.exists() or destination.is_relative_to(project.root):
        raise ValueError("Choose a new package folder outside the source project.")

    with TemporaryDirectory(prefix=".prefab-", dir=destination.parent) as temporary:
        payload = Path(temporary) / "package"
        payload.mkdir()
        files = {}

        def copy(src, relative):
            target = resolve_asset_path(payload, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
            files[relative] = _digest(target)

        copy(prefab_path, "entity.prefab")
        entries = {}
        for key, kind in dependencies.items():
            asset = project.assets.get(key)
            if asset is None or not asset.provenance.reusable:
                raise ValueError(f"Reusable redistribution permission is required for {asset.name if asset else key}.")
            path = project.path(key, kind)
            prefix = f"assets/{key}"
            relative = f"{prefix}/{path.name}"
            for file in _asset_files(path, kind):
                copy(file, f"{prefix}/{file.relative_to(path.parent).as_posix()}")
            entries[str(key)] = {"path": relative, "provenance": asdict(asset.provenance)}
        for source in sources:
            copy(source.path, source.relative)
            if files[source.relative] != source.digest:
                raise ValueError(f"Script changed during export: {source.relative}")
        _atomic_json(payload / MANIFEST, {
            "version": 1, "name": record.name, "provenance": asdict(record.provenance),
            "assets": entries, "scripts": {path: asdict(script_provenance) for path in scripts}, "files": files,
        })
        payload.rename(destination)
    return destination


def import_prefab(project, manifest):
    manifest = Path(manifest)
    if manifest.name != MANIFEST:
        raise ValueError(f"Choose {MANIFEST}.")
    root = manifest.parent.resolve()
    try:
        data = read_json(resolve_asset_path(root, MANIFEST))
        if type(data["version"]) is not int or data["version"] != 1:
            raise ValueError("Unsupported prefab package version.")
        if not isinstance(data["name"], str) or not data["name"].strip():
            raise ValueError("A prefab package needs a name.")
        files = data["files"]
        if len({name.casefold() for name in files}) != len(files):
            raise ValueError("Package contains case-insensitive path collisions.")
        package_id = uuid4()
        with TemporaryDirectory(prefix=".prefab-", dir=project.root) as temporary:
            work = Path(temporary)
            snapshot = work / "package"
            snapshot.mkdir()
            for relative, digest in files.items():
                source = resolve_asset_path(root, relative)
                target = resolve_asset_path(snapshot, relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                if _digest(target) != digest:
                    raise ValueError(f"Package file digest mismatch: {relative}")
            _, scene = decode_scene(read_json(snapshot / "entity.prefab"))
            dependencies, scripts = prefab_dependencies(scene)
            if set(data["assets"]) != {str(key) for key in dependencies} or set(data["scripts"]) != set(scripts):
                raise ValueError("Package dependency manifest does not match its prefab.")
            staging_root = work / "staged"
            staging_root.mkdir()
            staged = Project(staging_root, package_id, scene)
            remapped = {}
            expected = {"entity.prefab", *scripts}
            for key, kind in dependencies.items():
                entry = data["assets"][str(key)]
                origin = Provenance(**entry["provenance"])
                relative = entry["path"]
                if not origin.reusable or not relative.startswith(f"assets/{key}/"):
                    raise ValueError("Invalid asset location or missing reusable redistribution permission.")
                path = resolve_asset_path(snapshot, relative)
                expected.update(file.relative_to(snapshot).as_posix() for file in _asset_files(path, kind))
                record = staged.import_asset(path, origin)
                if record.kind != kind:
                    raise ValueError(f"Package asset {relative} has the wrong type.")
                remapped[key] = record.id
            for source in check_scripts(Project(snapshot, package_id, scene), scripts):
                origin = Provenance(**data["scripts"][source.relative])
                if not origin.reusable:
                    raise ValueError(f"Missing reusable redistribution permission: {source.relative}")
                script = staged.resolve(source.relative)
                script.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source.path, script)
            if scripts:
                _atomic_json(staged.resolve("scripts/prefab-script-provenance.json"), data["scripts"])
            if set(files) != expected:
                raise ValueError("Package file list does not match its dependencies.")
            for entity in scene.entities():
                for item in scene.components(entity.id):
                    if isinstance(item, ModelAsset):
                        scene.set_component(entity.id, replace(item, asset_id=remapped[item.asset_id]))
                    elif isinstance(item, LodModels):
                        scene.set_component(entity.id, replace(
                            item, asset_ids=tuple(remapped[asset_id] for asset_id in item.asset_ids)))
                    elif isinstance(item, MaterialOverride) and item.texture_id is not None:
                        scene.set_component(entity.id, replace(item, texture_id=remapped[item.texture_id]))
                    elif isinstance(item, ScriptBinding):
                        scene.set_component(entity.id, replace(item, path=f"scripts/{package_id}/{item.path[8:]}"))
            prefab = staged.add_prefab(data["name"], scene, Provenance(**data["provenance"]))
            records = {}
            for item in staged.assets.values():
                source_path = staged.resolve(item.path)
                records[item.id] = replace(item, path=f"assets/{package_id}/{source_path.parent.name}/{source_path.name}")
            asset_dir = project.resolve(f"assets/{package_id}")
            asset_dir.parent.mkdir(exist_ok=True)
            if scripts:
                script_dir = project.resolve(f"scripts/{package_id}")
                script_dir.parent.mkdir(exist_ok=True)
                _rename_transient(staged.resolve("scripts"), script_dir)
            try:
                _rename_transient(staged.resolve("assets"), asset_dir)
            except OSError:
                if scripts:
                    _rename_transient(script_dir, staged.resolve("scripts"))
                raise
            project.assets.update(records)
            return records[prefab.id], scripts
    except (AttributeError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Malformed prefab package.") from exc
