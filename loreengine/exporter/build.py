"""Preflight, stage, freeze and inventory a Windows standalone candidate."""

import argparse
from dataclasses import asdict
from hashlib import file_digest
from importlib.metadata import distribution
import os
from pathlib import Path
import shutil
from struct import unpack
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from time import sleep
from zipfile import ZipFile

from panda3d.core import PNMImage, StringStream

from loreengine.assets.formats import model_dependencies
from loreengine.assets.presentation import PRESENTATION, Presentation
from loreengine.assets.project import Project, _atomic_json, read_json
from loreengine.gameplay.room import is_room_scene, make_room, prepare_audio
from loreengine.gameplay.scenes import approved_room_sources, playback_scenes, project_graph, validate_camera

from .inventory import CG_HASHES, digest, inventory, require_review


ROOT = Path(__file__).resolve().parents[2]
WHEEL_DIR = ROOT / "spikes/stage00/build/__whl_cache__/win_amd64_cp313"
PANDA_WHEEL = "panda3d-1.10.16-cp313-cp313-win_amd64.whl"
PANDA_SHA = "0e505261bb58d8402d0099c291f1a3459acfdd38f3e7d666e72aa2e1ea5dc46f"
SYSTEM_VC_DLLS = {"msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"}
VC_REDIST_URL = "https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/"
SETUP = """from setuptools import setup
from pathlib import Path
import json
setup(name="loreengine-export", version="0.0.0",
      options={"build_apps": json.loads(Path("freeze.json").read_text(encoding="utf-8"))})
"""
ENGINE_PACKAGES = ("assets", "gameplay", "narrative", "runtime", "sdk")
FREEZER_APP = "LoreEngineGame"
PUBLISH_RETRY_DELAYS = (0.1, 0.25, 0.5, 1, 2, 3)


def preflight(root, startup, resolution, approvals):
    if startup not in ("scene", "room", "story"):
        raise ValueError("startup must be scene, room or story")
    project = Project.open(root)
    width, height = project.settings.resolution if resolution is None else resolution
    if not 320 <= width <= 3840 or not 240 <= height <= 2160:
        raise ValueError("resolution must fit within 320×240 through 3840×2160")
    if startup == "room" and not is_room_scene(project.scene):
        raise ValueError("room startup needs the first-person room project")
    graph = project_graph(project, read_json(project.resolve("story.json"))) if startup == "story" else None
    if startup == "story":
        Presentation.read(project).resources(project)
    scenes = playback_scenes(project, startup, graph)
    validate_camera(scenes[0], "The startup project")
    messages = project.diagnostics(scenes[0])
    for scene in scenes[1:]:
        messages.extend(project.scene_diagnostics(scene, check_files=False))
    if messages:
        raise ValueError("\n".join(messages))
    return project, approved_room_sources(project, approvals, scenes=scenes)


def stage_project(project, sources, startup, resolution, output):
    game = output / "game"
    game.mkdir()
    staged = Project(game, project.scene_id, project.scene, project.assets.values(),
                     name=project.name, project_id=project.project_id, settings=project.settings,
                     scene_name=project.scenes[project.scene_id].name,
                     additional_scenes=[item for item in project.scenes.values() if item.id != project.scene_id],
                     startup_scene_id=project.startup_scene_id if project.has_scene_catalog else None)
    staged.save(project.scene)
    for record in project.assets.values():
        source = project.path(record.id, record.kind)
        target = staged.resolve(record.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if record.kind == "model":
            for name, resource in model_dependencies(source):
                destination = staged.resolve(target.parent.relative_to(game).as_posix() + "/" + name)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(resource, destination)
    graph = None
    if startup == "story":
        target = staged.resolve("story.json")
        shutil.copyfile(project.resolve("story.json"), target)
        graph = project_graph(staged, read_json(target))
        presentation = Presentation.read(project)
        if project.resolve(PRESENTATION).is_file():
            presentation.write(staged)
        for name in presentation.notices:
            relative = f"notices/{name}"
            target = staged.resolve(relative)
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(project.resolve(relative), target)
        presentation.resources(staged)
    for relative, source in sources.items():
        target = staged.resolve(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = source.path.read_bytes()
        target.write_bytes(raw)
        if digest(target) != source.digest:
            raise ValueError(f"approved script changed during export: {relative}")
    digests = {name: source.digest for name, source in sources.items()}
    approved_room_sources(staged, digests, scenes=playback_scenes(staged, startup, graph))
    if startup != "scene":
        audio = output / "audio-work"
        audio.mkdir()
        generated, _ = prepare_audio(audio, make_room())
        generated.root.rename(output / "cues")
        shutil.rmtree(audio)
    _atomic_json(output / "game.json", {"id": str(project.scene_id), "project_id": str(project.project_id),
                 "startup": startup, "title": project.name, "fullscreen": project.settings.fullscreen,
                 "resolution": list(project.settings.resolution if resolution is None else resolution),
                 "sources": digests})


def read_icon(path):
    path = Path(path)
    if path.suffix.lower() != ".png":
        raise ValueError("Choose a PNG file for the game icon.")
    limit = 1024 * 1024
    with path.open("rb") as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError("The game icon PNG must be 1 MiB or smaller.")
    if len(data) < 24 or data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("The game icon file is not a valid PNG.")
    width, height = unpack(">II", data[16:24])
    if width != height or not 32 <= width <= 256:
        raise ValueError("The game icon must be square and between 32 and 256 pixels per side.")
    if not PNMImage().read(StringStream(data), "game-icon.png"):
        raise ValueError("Could not decode the game icon PNG.")
    return data


def freeze(work, wheel, log, *, icon=None, pbr=False):
    package = work / "loreengine"
    package.mkdir()
    (package / "__init__.py").touch()
    for name in ENGINE_PACKAGES:
        destination = package / name
        shutil.copytree(ROOT / "loreengine" / name, destination, ignore=shutil.ignore_patterns("__pycache__"))
        (destination / "__init__.py").touch()
    shutil.copyfile(Path(__file__).with_name("launch.py"), work / "launch_game.py")
    (work / "requirements.txt").write_text(wheel.as_uri() + "\n", encoding="utf-8")
    (work / "setup.py").write_text(SETUP, encoding="utf-8")
    options = {
        "gui_apps": {FREEZER_APP: "launch_game.py"}, "platforms": ["win_amd64"],
        "requirements_path": "requirements.txt", "use_optimized_wheels": False, "plugins": ["pandagl"],
        "include_modules": {FREEZER_APP: ["ctypes", "gltf"] + (["simplepbr"] if pbr else [])},
        "exclude_modules": {"*": ["PySide6", "shiboken6", "loreengine.editor", "loreengine.intelligence",
                                  "tkinter", "setuptools", "pip", "pytest", "test", "gltf.viewer",
                                  "_testcapi", "_testinternalcapi", "_testlimitedcapi"]
                            + ([] if pbr else ["simplepbr"])},
        "extra_prc_data": "audio-library-name null\n",
    }
    if icon is not None:
        (work / "game-icon.png").write_bytes(icon)
        options["icons"] = {FREEZER_APP: "game-icon.png"}
    _atomic_json(work / "freeze.json", options)
    env = dict(os.environ, PIP_NO_INDEX="1", PYTHONUTF8="1")
    env.pop("PYTHONPATH", None)
    with log.open("w", encoding="utf-8") as stream:
        result = subprocess.run([sys.executable, "setup.py", "build_apps"], cwd=work, env=env,
                                stdout=stream, stderr=subprocess.STDOUT, timeout=300)
    if result.returncode:
        raise ValueError(f"Panda3D build failed ({result.returncode}). See {log}")
    return work / "build/win_amd64"


def copy_notices(output, wheel, project):
    folder = output / "licenses"
    folder.mkdir()
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            path = Path(name)
            if ".dist-info/" in name and path.name.lower().startswith(("license", "notice", "copying")):
                (folder / f"Panda3D-{path.name}").write_bytes(archive.read(name))
    packages = ["panda3d-gltf", "typing-extensions"]
    if project.settings.render_pipeline == "pbr":
        packages.append("panda3d-simplepbr")
    for package in packages:
        dist = distribution(package)
        for item in dist.files or ():
            if ".dist-info/" in item.as_posix() and item.name.lower().startswith(("license", "notice", "copying")):
                shutil.copyfile(dist.locate_file(item), folder / f"{package}-{item.name}")
    for name in ("03", "05"):
        source = ROOT / f"docs/stages/{name}-fixture-license.md"
        shutil.copyfile(source, folder / source.name)
    if digest(wheel) == PANDA_SHA:
        for name in ("Bullet-2.84.txt", "CPython-3.13.11.txt", "OpenSSL-3.0.18.txt"):
            shutil.copyfile(ROOT / "licenses" / name, folder / name)
    origin = ROOT / "licenses/NVIDIA-Cg-3.1.0013.pdf"
    if any(path.name.lower() in CG_HASHES for path in output.glob("*.dll")):
        if digest(origin) != "5cdad9e8d8da32b9e298355382bd52711860b43db57b1f071d8f8ad6d36e6ff3":
            raise ValueError("Cg license text digest does not match the verified archive")
        shutil.copyfile(origin, folder / origin.name)
    _atomic_json(folder / "asset-credits.json", {item.path: asdict(item.provenance) for item in project.assets.values()})


def identify_native(records, wheel, executable):
    by_hash = {item["sha256"]: item for item in records if "imports" in item}
    names = {Path(item["path"]).name.lower() for item in by_hash.values()}
    with ZipFile(wheel) as archive:
        for member in archive.namelist():
            path = Path(member)
            name = path.name.lower()
            if path.parent.as_posix() == "panda3d" and name.endswith(".pyd") and ".cp313-" in name:
                name = f"panda3d.{name.split('.', 1)[0]}.pyd"
            if name not in names:
                continue
            with archive.open(member) as stream:
                key = file_digest(stream, "sha256").hexdigest()
            if key in by_hash:
                by_hash[key]["origin"] = f"{wheel.name}!/{member}"
    for item in by_hash.values():
        if item["path"] == executable:
            item["origin"] = "Generated by Panda3D build_apps from LoreEngine"
        item.setdefault("origin", "Requires additional provenance review")


def use_system_vc_runtime(payload):
    removed = set()
    for path in payload.iterdir():
        name = path.name.lower()
        if path.is_file() and (name in SYSTEM_VC_DLLS or name.startswith("api-ms-win-crt-")):
            path.unlink()
            removed.add(name)
    (payload / "WINDOWS-PREREQUISITES.txt").write_text(
        "Requires Windows 10 or 11 x64 and the Microsoft Visual C++ v14 Redistributable x64.\n"
        f"Obtain and install the x64 prerequisite directly from Microsoft: {VC_REDIST_URL}\n"
        "The game runs offline once the prerequisite is installed.\n", encoding="utf-8",
    )
    return sorted(removed)


def publish_payload(payload, output, log):
    for delay in (*PUBLISH_RETRY_DELAYS, None):
        if output.exists():
            raise ValueError(f"Choose a new output folder. {output} already exists.")
        try:
            payload.rename(output)
        except OSError as exc:
            if getattr(exc, "winerror", None) not in {5, 32, 33}:
                raise
            with log.open("a", encoding="utf-8") as stream:
                stream.write(f"\nCould not publish the completed export: {exc}\n")
                if delay is not None:
                    stream.write(f"Retrying publication in {delay:g} seconds.\n")
            if delay is None:
                raise OSError(f"Windows denied access while publishing the completed export to {output}. "
                              f"See the build log at {log}.") from exc
            sleep(delay)
        else:
            return


def build(root, output, *, startup="story", resolution=None, approvals=None, wheel=None, cg_free=False,
          system_vc_runtime=False, output_parent=False, icon=None):
    if sys.platform != "win32" or sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32:
        raise ValueError("building this export requires Windows x64 and CPython 3.13")
    output = Path(output).resolve()
    root = Path(root).resolve()
    if output_parent:
        project, sources = preflight(root, startup, resolution, approvals or {})
        output = output / project.name
    if output.exists() or output.is_relative_to(root):
        raise ValueError("choose a new output folder outside the project")
    if not output_parent:
        project, sources = preflight(root, startup, resolution, approvals or {})
    icon_data = read_icon(icon) if icon is not None else None
    wheel = Path(wheel or WHEEL_DIR / PANDA_WHEEL).resolve()
    if not wheel.is_file():
        raise ValueError(f"cached Panda3D wheel is missing: {wheel}")
    wheel_digest = digest(wheel)
    if not cg_free and wheel_digest != PANDA_SHA:
        raise ValueError("stock Panda3D wheel does not match the audited digest")
    if cg_free and wheel_digest == PANDA_SHA:
        raise ValueError("the stock Panda3D wheel includes NVIDIA Cg; provide a Cg-free wheel")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="loreexport-", dir=output.parent, ignore_cleanup_errors=True) as temporary:
        work = Path(temporary)
        log = output.with_name(output.name + ".build.log")
        try:
            with log.open("x", encoding="utf-8"):
                pass
        except FileExistsError:
            with NamedTemporaryFile(dir=output.parent, prefix=f"{output.name}.", suffix=".build.log",
                                    delete=False) as retry_log:
                log = Path(retry_log.name)
        payload = freeze(work, wheel, log, icon=icon_data,
                         pbr=project.settings.render_pipeline == "pbr")
        executable = f"{project.name}.exe"
        frozen = payload / f"{FREEZER_APP}.exe"
        if frozen.name != executable:
            frozen.rename(payload / executable)
        stage_project(project, sources, startup, resolution, payload)
        removed = use_system_vc_runtime(payload) if system_vc_runtime else []
        copy_notices(payload, wheel, project)
        records = inventory(payload)
        if cg_free and any(Path(record["path"]).name.lower() in CG_HASHES
                           or CG_HASHES.keys() & set(record.get("imports", ())) for record in records):
            raise ValueError("the selected Panda3D wheel still includes or imports NVIDIA Cg")
        unresolved = external_imports(records, prerequisite=SYSTEM_VC_DLLS if system_vc_runtime else ())
        if unresolved:
            raise ValueError("unresolved native dependencies: " + ", ".join(unresolved))
        identify_native(records, wheel, executable)
        sbom = {"format": "LoreEngine payload inventory", "version": 1, "target": "win_amd64",
                "wheel_sha256": wheel_digest, "files": records, "release_status": "test-candidate; commercial clearance pending",
                "system_audio": {"name": "Windows XAudio2 2.9", "module": "xaudio2_9.dll", "bundled": False}}
        if system_vc_runtime:
            sbom["external_runtime"] = {"name": "Microsoft Visual C++ v14 Redistributable x64",
                                        "source": VC_REDIST_URL, "omitted_files": removed}
        _atomic_json(payload / "sbom.json", sbom)
        publish_payload(payload, output, log)
    return output


def review_payload(output, review):
    output = Path(output).resolve()
    recorded = read_json(output / "sbom.json")
    records = inventory(output)
    files = [entry for entry in records if entry["path"] != "sbom.json"]
    if files != [{key: value for key, value in item.items() if key != "origin"} for item in recorded["files"]]:
        raise ValueError("export payload changed after inventory")
    return require_review(records, read_json(Path(review)))


def external_imports(records, *, prerequisite=()):
    bundled = {Path(entry["path"]).name.lower() for entry in records if "imports" in entry}
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    names = {name for entry in records for name in entry.get("imports", ())}
    return sorted(name for name in names - bundled - set(prerequisite)
                  if not name.startswith(("api-ms-win-", "ext-ms-win-")) and not (system / name).is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--startup", choices=("scene", "room", "story"), default="story")
    parser.add_argument("--resolution", type=int, nargs=2)
    parser.add_argument("--approved-source", action="append", default=[])
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--cg-free", action="store_true")
    parser.add_argument("--system-vc-runtime", action="store_true")
    parser.add_argument("--output-parent", action="store_true", help="Create the named game folder inside OUTPUT.")
    parser.add_argument("--icon", type=Path, help="Optional square PNG to embed in the Windows executable.")
    parser.add_argument("--verify-review", type=Path, metavar="CLEARANCE_JSON")
    args = parser.parse_args()
    try:
        if args.verify_review is not None:
            review_payload(args.project, args.verify_review)
            print("The review evidence matches the exact candidate.")
            return
        if args.output is None:
            parser.error("provide an output folder")
        print(build(args.project, args.output, startup=args.startup, resolution=args.resolution,
                    approvals=dict(value.rsplit("=", 1) for value in args.approved_source), wheel=args.wheel,
                    cg_free=args.cg_free, system_vc_runtime=args.system_vc_runtime, output_parent=args.output_parent,
                    icon=args.icon))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Export failed. {exc}\n")


if __name__ == "__main__":
    main()
