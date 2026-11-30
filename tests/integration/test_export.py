"""A real Panda3D freezer build and relocated Windows native launch."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic, sleep

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from loreengine.assets.project import Project, Provenance, read_json
from loreengine.exporter.build import PANDA_WHEEL, WHEEL_DIR, build, review_payload
from loreengine.editor.window import EditorWindow
from loreengine.gameplay.room import make_room
from loreengine.runtime.components import ModelAsset
from tools.stage03_fixture import generate


def find_windows(pid):
    user32 = ctypes.windll.user32
    windows = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback
    def collect(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(handle):
            name = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(handle, name, len(name))
            windows.append((handle, name.value))
        return True

    user32.EnumWindows(collect, 0)
    return windows


def test_editor_runs_export_preflight_in_child(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    project = Project.create(tmp_path / "room", make_room())
    destination = tmp_path / "existing"
    destination.mkdir()
    try:
        window.projects.set_project(project)
        assert window.exporter.action.isEnabled()
        window.exporter.start(project.root, destination, "room", 960, 640, {})
        assert not window.exporter.action.isEnabled()
        for _ in range(100):
            if window.exporter.action.isEnabled():
                break
            QTest.qWait(50)
        assert window.exporter.action.isEnabled()
        assert "choose a new output folder" in window.console.toPlainText()
        assert list(destination.iterdir()) == []
    finally:
        if window.exporter.active():
            window.exporter.process.kill()
            window.exporter.process.waitForFinished(5000)
        window.close()
        app.processEvents()


@pytest.mark.skipif(sys.platform != "win32", reason="the freezer and native window check require Windows x64")
def test_relocated_story_export_starts_without_python_path(tmp_path):
    wheel = WHEEL_DIR / PANDA_WHEEL
    if not wheel.is_file():
        pytest.skip("cache the pinned Windows Panda3D wheel before running the freezer test")
    scene = make_room()
    project = Project.create(tmp_path / "room", scene)
    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    model = project.import_asset(fixtures / "pyramid.glb",
                                 Provenance("LoreEngine", "Stage 03 fixture", "Fixture license", "Transfer allowed"))
    entity = scene.create("Export pyramid")
    scene.add_component(entity.id, ModelAsset(model.id))
    project.save(scene)
    fixture = Path(__file__).resolve().parents[2] / "examples/narrative/room_story.json"
    shutil.copyfile(fixture, project.resolve("story.json"))
    output = build(project.root, tmp_path / "export", resolution=(960, 640))
    destination = output.rename(tmp_path / "relocated game")
    payload = read_json(destination / "sbom.json")
    names = {entry["path"].lower() for entry in payload["files"]}
    assert "licenses/panda3d-license.txt" in names
    assert "licenses/nvidia-cg-3.1.0013.pdf" in names
    assert "licenses/cpython-3.13.11.txt" in names
    assert "licenses/openssl-3.0.18.txt" in names
    assert f"game/{model.path.lower()}" in names
    cues = Project.open(destination / "cues")
    assert {record.name for record in cues.assets.values()} == {"key", "door", "switch"}
    for record in cues.assets.values():
        assert cues.path(record.id, "audio").read_bytes().startswith(b"RIFF")
    assert {"cg.dll", "cggl.dll"} <= names
    assert not any(token in name for name in names for token in ("ollama", "pyside", "shiboken", ".gguf"))
    assert any("cg.dll" in row.get("imports", ()) for row in payload["files"])
    review = tmp_path / "review.json"
    review.write_text(json.dumps({"reviewer": "fixture", "files": {}, "native": {}}), encoding="utf-8")
    with pytest.raises(ValueError, match="exact export payload"):
        review_payload(destination, review)

    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    data = tmp_path / "player data"
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    env["LOCALAPPDATA"] = str(data)
    log = data / "LoreEngine" / str(project.scene_id) / "runtime.log"
    exe = destination / "LoreEngineGame.exe"
    process = subprocess.Popen([str(exe)], cwd=unrelated, env=env)
    try:
        handle = None
        end = monotonic() + 20
        while monotonic() < end and process.poll() is None:
            handle = next((hwnd for hwnd, title in find_windows(process.pid) if "Narrative Room" in title), None)
            if handle and log.exists() and "Started runtime" in log.read_text(encoding="utf-8"):
                break
            sleep(0.1)
        details = log.read_text(encoding="utf-8") if log.exists() else "No runtime log"
        assert handle is not None, details
        assert "Starting story at 960 x 640" in details
        assert "Started runtime" in details
        assert "Export pyramid:" not in details
        client = wintypes.RECT()
        assert ctypes.windll.user32.GetClientRect(handle, ctypes.byref(client))
        assert (client.right, client.bottom) == (960, 640)
        assert ctypes.windll.user32.PostMessageW(handle, 0x0010, 0, 0)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
