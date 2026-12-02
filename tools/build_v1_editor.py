"""Build the local LoreEngine 1.0.0 portable editor from the pinned Windows venv."""

import argparse
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from loreengine.exporter.build import PANDA_SHA, PANDA_WHEEL, WHEEL_DIR
from loreengine.exporter.inventory import digest


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "release/v1-windows-x64/LoreEngineEditor.exe"
PACKAGE_VERSIONS = {
    "Panda3D": "1.10.16",
    "panda3d-gltf": "1.3.0",
    "panda3d-simplepbr": "0.13.1",
    "PySide6-Essentials": "6.8.3",
    "shiboken6": "6.8.3",
    "typing-extensions": "4.16.0",
    "pip": "25.2",
    "setuptools": "75.8.2",
    "packaging": "26.4",
}
SKIP_CPYTHON = {
    "__pycache__", "site-packages", "test", "tests", "idlelib", "tkinter",
    "turtle.py", "turtledemo", "_tkinter.pyd", "tcl86t.dll", "tk86t.dll",
}
# Editor input uses the glTF loader and winsound. These wheel plugins are not used.
SKIP_PANDA = {
    "avcodec-55.dll", "avformat-55.dll", "avutil-52.dll", "cgD3D9.dll",
    "d3dx9_43.dll", "fmodex64.dll", "libp3ffmpeg.dll", "libp3fmod_audio.dll",
    "libpandadx9.dll", "swresample-0.dll", "swscale-2.dll",
}
IGNORE_CACHE = shutil.ignore_patterns("__pycache__", "*.pyc")


def requires_system_runtime(filename):
    name = filename.lower()
    return name.endswith(".dll") and name.startswith(
        ("api-ms-win-crt-", "msvcp140", "vcruntime140", "concrt140", "vcamp140",
         "vccorlib140", "vcomp140")
    )


def copy_python(destination):
    base = Path(sys.base_prefix)
    destination.mkdir()
    for name in ("python.exe", "python313.dll", "python3.dll", "LICENSE.txt"):
        shutil.copy2(base / name, destination / name)
    for name in ("Lib", "DLLs"):
        shutil.copytree(base / name, destination / name, ignore=lambda _, names: [
            item for item in names if item in SKIP_CPYTHON or item.startswith("_test")
        ])
    (destination / "python313._pth").write_text(
        "Lib\nDLLs\nLib/site-packages\n../app\nimport site\n", encoding="ascii"
    )


def copy_packages(destination, notices, packages):
    for name, package in packages.items():
        for file in package.files:
            if ".." in file.parts or "__pycache__" in file.parts or file.suffix == ".pyc":
                continue
            if file.parts[0] in {"deploy_libs", "panda3d_tools"} or file.name in SKIP_PANDA:
                continue
            if requires_system_runtime(file.name):
                continue
            source = package.locate_file(file)
            target = destination / file
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            if ".dist-info/" in file.as_posix() and file.name.lower().startswith(("license", "notice", "copying")):
                shutil.copy2(source, notices / f"{name}-{file.name}")


def build(output):
    if os.name != "nt" or sys.version_info[:3] != (3, 13, 7) or sys.maxsize < 2**32:
        raise ValueError("build with the v1 Windows x64 CPython 3.13.7 environment")
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != "1.0.0":
        raise ValueError("build from the LoreEngine 1.0.0 source branch")
    if not LAUNCHER.is_file():
        raise ValueError(f"compile the launcher first: {LAUNCHER}")
    wheel = WHEEL_DIR / PANDA_WHEEL
    if not wheel.is_file() or digest(wheel) != PANDA_SHA:
        raise ValueError(f"the audited v1 Panda3D export wheel is required at {wheel}")
    packages = {name: distribution(name) for name in PACKAGE_VERSIONS}
    for name, version in PACKAGE_VERSIONS.items():
        if packages[name].version != version:
            raise ValueError(f"{name} {version} is required, found {packages[name].version}")

    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"choose a fresh output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="lore-editor-", dir=output.parent) as work:
        bundle = Path(work) / "package"
        bundle.mkdir()
        shutil.copy2(LAUNCHER, bundle / LAUNCHER.name)
        app = bundle / "app"
        app.mkdir()
        for directory in ("loreengine", "examples", "licenses"):
            shutil.copytree(ROOT / directory, app / directory, ignore=IGNORE_CACHE)
        for file in ("VERSION", "THIRD_PARTY.md", "LICENSE_POLICY.md", "docs/sdk/README.md",
                     "docs/stages/03-fixture-license.md", "docs/stages/05-fixture-license.md"):
            (app / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, app / file)
        export_wheel = app / wheel.relative_to(ROOT)
        export_wheel.parent.mkdir(parents=True)
        shutil.copy2(wheel, export_wheel)

        python = bundle / "python"
        copy_python(python)
        notices = app / "licenses"
        shutil.copy2(python / "LICENSE.txt", notices / "CPython-3.13.7.txt")
        copy_packages(python / "Lib/site-packages", notices, packages)
        shutil.copy2(LAUNCHER.with_name("README.md"), bundle / "README.md")
        manifest = {
            "version": "1.0.0",
            "target": "win_amd64",
            "python": "3.13.7",
            "packages": PACKAGE_VERSIONS,
            "sha256": {path.relative_to(bundle).as_posix(): digest(path)
                       for path in sorted(bundle.rglob("*")) if path.is_file()},
        }
        (bundle / "payload.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        if output.exists():
            raise FileExistsError(f"output already exists: {output}")
        bundle.rename(output)
    return output / LAUNCHER.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / "build/LoreEngine-1.0.0-Windows-x64")
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
