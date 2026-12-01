"""A real Panda3D freezer build and relocated Windows native launch."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep

import pytest
from panda3d.core import Filename, PNMImage
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QLineEdit, QSpinBox

from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project, Provenance, read_json
from loreengine.assets.settings import ProjectSettings
from loreengine.exporter.build import PANDA_WHEEL, WHEEL_DIR, build, review_payload
from loreengine.editor.window import EditorWindow
from loreengine.gameplay.room import DOOR, make_room
from loreengine.gameplay.scenes import dispatch_id, project_graph
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Story
from loreengine.runtime.components import ModelAsset, ScriptBinding
from loreengine.sdk.source import read_source
from tools.stage03_fixture import generate
from tools.stage10_demo import create as create_last_room
from tools.stage16_fixture import make_fixture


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


def press_windows_key(handle, key):
    user32 = ctypes.windll.user32
    scan = user32.MapVirtualKeyW(key, 0) << 16
    assert user32.PostMessageW(handle, 0x0100, key, scan | 1)
    assert user32.PostMessageW(handle, 0x0101, key, scan | 0xC0000001)


def wait_for_game_log(process, log, title, message):
    end = monotonic() + 20
    details = ""
    while monotonic() < end and process.poll() is None:
        handle = next((hwnd for hwnd, text in find_windows(process.pid) if text == title), None)
        if log.is_file():
            details = log.read_text(encoding="utf-8")
        if handle and message in details:
            return handle
        sleep(0.1)
    pytest.fail(f"Expected {message!r} in the native game window.\n{details}")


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


def test_export_action_opens_named_export_dialog(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    try:
        project = Project.create(tmp_path / "room", make_room(), name="Café Atrium")
        project.settings = ProjectSettings(width=960, height=640)
        window.projects.set_project(project)
        observed = {}

        def inspect_dialog():
            dialog = app.activeModalWidget()
            if isinstance(dialog, QDialog):
                try:
                    observed["title"] = dialog.windowTitle()
                    observed["resolution"] = [field.value() for field in dialog.findChildren(QSpinBox)]
                    observed["destinations"] = [field.placeholderText() for field in dialog.findChildren(QLineEdit)]
                    observed["labels"] = [label.text() for label in dialog.findChildren(QLabel)]
                finally:
                    dialog.reject()

        timer = QTimer(window, singleShot=True)
        timer.timeout.connect(inspect_dialog)
        timer.start(0)
        window.exporter.action.trigger()
        assert observed["title"] == "Export Standalone"
        assert observed["resolution"] == [960, 640]
        assert "Folder that will contain the export" in observed["destinations"]
        assert "Default application icon" in observed["destinations"]
        assert "Café Atrium / Café Atrium.exe" in observed["labels"]
    finally:
        window.close()
        app.processEvents()


@pytest.mark.skipif(sys.platform != "win32", reason="the freezer and native window check require Windows x64")
@pytest.mark.parametrize("custom_icon", [True, False], ids=["custom-icon", "default-icon"])
def test_relocated_story_export_starts_without_python_path(tmp_path, custom_icon):
    wheel = WHEEL_DIR / PANDA_WHEEL
    if not wheel.is_file():
        pytest.skip("cache the pinned Windows Panda3D wheel before running the freezer test")
    project = create_last_room(tmp_path / "room", name="Café Atrium")
    scene = project.scene
    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    model = project.import_asset(fixtures / "pyramid.glb",
                                 Provenance("LoreEngine", "Stage 03 fixture", "Fixture license", "Transfer allowed"))
    entity = scene.create("Export pyramid")
    scene.add_component(entity.id, ModelAsset(model.id))
    audio = project.import_asset(fixtures / "tone.wav", model.provenance)
    relative = "scripts/music_probe.py"
    script = project.resolve(relative)
    script.parent.mkdir()
    script.write_text(f"""from logging import info
from uuid import UUID
from loreengine.sdk import Behaviour

class Script(Behaviour):
    def on_start(self, context):
        context.play_music(UUID("{audio.id}"))
        context.play_audio(UUID("{audio.id}"))
        context.set_audio_gain("music", 0.25)
        context.stop_music()
        info("Native music and effects calls succeeded")
""", encoding="utf-8")
    scene.add_component(DOOR, ScriptBinding(relative))
    approvals = {relative: read_source(project, relative).digest}
    project.settings = ProjectSettings(version="2.1.0", developer="Atrium Studio",
                                       width=960, height=640, fullscreen=custom_icon)
    project.save(scene)
    parent = tmp_path / "exports"
    icon = None
    if custom_icon:
        icon = tmp_path / "Game Logo.png"
        image = PNMImage(256, 256, 4)
        image.fill(1, 0, 1)
        image.alphaFill(1)
        assert image.write(Filename.fromOsSpecific(str(icon)))
    output = build(project.root, parent, approvals=approvals, output_parent=True, system_vc_runtime=True, icon=icon)
    assert output == parent / project.name
    with pytest.raises(ValueError, match="new output folder"):
        build(project.root, parent, approvals=approvals, resolution=(960, 640), output_parent=True)
    destination = output.rename(tmp_path / "relocated game")
    payload = read_json(destination / "sbom.json")
    names = {entry["path"].lower() for entry in payload["files"]}
    exe_name = f"{project.name}.exe"
    launcher = next(entry for entry in payload["files"] if entry["path"] == exe_name)
    assert launcher["origin"] == "Generated by Panda3D build_apps from LoreEngine"
    assert "loreenginegame.exe" not in names
    assert "windows-prerequisites.txt" in names
    assert "licenses/panda3d-license.txt" in names
    assert "licenses/nvidia-cg-3.1.0013.pdf" in names
    assert "licenses/cpython-3.13.11.txt" in names
    assert "licenses/openssl-3.0.18.txt" in names
    assert f"game/{model.path.lower()}" in names
    assert f"game/{audio.path.lower()}" in names
    staged = Project.open(destination / "game")
    assert staged.settings == project.settings
    assert staged.scenes[dispatch_id(staged)].name == "Dispatch"
    assert not any("xaudio" in name or "openal" in name for name in names)
    ffi = next(entry for entry in payload["files"] if entry["path"] == "libffi-8.dll")
    assert ffi["origin"] == f"{PANDA_WHEEL}!/deploy_libs/libffi-8.dll"
    assert "libffi - Copyright" in (destination / "licenses/CPython-3.13.11.txt").read_text(encoding="utf-8")
    assert payload["system_audio"] == {"name": "Windows XAudio2 2.9", "module": "xaudio2_9.dll", "bundled": False}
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
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    graph = project_graph(staged, read_json(staged.resolve("story.json")))
    story = Story(graph)
    for event in ("key_collected", "door_opened", "exit_entered"):
        story.event(event)
    slot = StorySlot(log.parent, graph)
    slot.write(story, {
        "scene": "dispatch", "position": [0, -2.1, 0.8], "yaw": 0, "pitch": 0,
        "key": True, "door": True, "exit": True, "flashlight": False, "room_light": True,
    }, checkpoint=True)
    exe = destination / exe_name
    if custom_icon:
        extract = ctypes.windll.shell32.ExtractIconExW
        extract.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.HICON),
                            ctypes.POINTER(wintypes.HICON), wintypes.UINT]
        extract.restype = wintypes.UINT
        handle = wintypes.HICON()
        assert extract(str(exe), 0, ctypes.byref(handle), None, 1) == 1
        assert handle
        assert ctypes.windll.user32.DestroyIcon(handle)
        assert "game-icon.png" not in names
    process = subprocess.Popen([str(exe)], cwd=unrelated, env=env)
    try:
        handle = wait_for_game_log(process, log, project.name, "Opened main menu")
        press_windows_key(handle, 0x0D)
        assert wait_for_game_log(process, log, project.name, "Loaded scene Maintenance") == handle
        details = log.read_text(encoding="utf-8")
        startup = "Starting story in borderless fullscreen" if custom_icon else "Starting story at 960 x 640"
        assert startup in details
        assert "Started runtime" in details
        assert "Native music and effects calls succeeded" in details
        assert "Export pyramid:" not in details
        client = wintypes.RECT()
        assert ctypes.windll.user32.GetClientRect(handle, ctypes.byref(client))
        if custom_icon:
            desktop = ctypes.windll.user32.GetSystemMetrics
            assert (client.right, client.bottom) == (desktop(0), desktop(1))
            style = ctypes.windll.user32.GetWindowLongW(handle, -16)
            assert not style & 0x00C00000  # WS_CAPTION
        else:
            assert (client.right, client.bottom) == (960, 640)
        press_windows_key(handle, 0x74)  # F5
        deadline = monotonic() + 5
        while not slot.path().exists() and monotonic() < deadline and process.poll() is None:
            sleep(0.1)
        manual_story, manual_room = slot.read()
        assert manual_story.node_id == "find_key" and manual_room["scene"] == "room"

        for key, message, count in ((0x77, "Loaded scene Dispatch", 1), (0x78, "Loaded scene Maintenance", 2)):
            press_windows_key(handle, key)  # F8, then F9
            deadline = monotonic() + 15
            while monotonic() < deadline and process.poll() is None:
                details = log.read_text(encoding="utf-8")
                if details.count(message) >= count:
                    break
                sleep(0.1)
            assert details.count(message) >= count, details
            assert find_windows(process.pid) == [(handle, project.name)]
        assert ctypes.windll.user32.PostMessageW(handle, 0x0010, 0, 0)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


@pytest.mark.skipif(sys.platform != "win32", reason="a relocated Windows EXE requires Windows")
def test_stage16_relocated_story_export_presentation_and_menu(tmp_path):
    wheel = WHEEL_DIR / PANDA_WHEEL
    if not wheel.is_file():
        pytest.skip("cache the pinned Windows Panda3D wheel before running the freezer test")
    project = make_fixture(tmp_path)
    origin = Provenance("LoreEngine", "tools/stage16_fixture.py", "Fixture notice", "Redistribution allowed")
    art = {}
    for screen in ("opening", "menu", "loading"):
        art[f"{screen}_art"] = project.import_asset(tmp_path / "artwork" / f"{screen}.png", origin).id
    project.save(project.scene)
    presentation = Presentation(opening_enabled=True, menu_title="Authored title",
                                notices=("fixture-notice.txt",), **art)
    presentation.write(project)
    target = build(project.root, tmp_path / "exports", startup="story", output_parent=True)
    target = target.rename(tmp_path / "relocated game")
    game_project = Project.open(target / "game")
    assert presentation == Presentation.read(game_project)
    for asset_id in art.values():
        assert game_project.assets[asset_id].provenance == origin
        assert game_project.path(asset_id, "texture").is_file()
    assert (target / "game/notices/fixture-notice.txt").is_file()
    assert (target / "licenses/Panda3D-LICENSE.txt").is_file()
    assert (target / "licenses/asset-credits.json").is_file()
    inventory = {row["path"] for row in read_json(target / "sbom.json")["files"]}
    assert {"game/presentation.json", "game/notices/fixture-notice.txt"} <= inventory

    system = Path(os.environ["SystemRoot"])
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    player_data = tmp_path / "player data"
    env.update(PATH=str(system / "System32"), LOCALAPPDATA=str(player_data))
    log = player_data / "LoreEngine" / str(project.project_id) / "runtime.log"
    exe = target / f"{project.name}.exe"
    process = subprocess.Popen([str(exe)], cwd=tmp_path, env=env)
    try:
        handle = wait_for_game_log(process, log, project.name, "Opened game opening")
        assert "Loaded scene Maintenance" not in log.read_text(encoding="utf-8")
        press_windows_key(handle, 0x0D)
        assert wait_for_game_log(process, log, project.name, "Opened main menu") == handle
        assert "Loaded scene Maintenance" not in log.read_text(encoding="utf-8")
        press_windows_key(handle, 0x0D)
        assert wait_for_game_log(process, log, project.name, "Loaded scene Maintenance") == handle
        assert find_windows(process.pid) == [(handle, project.name)]
        press_windows_key(handle, 0x1B)
        press_windows_key(handle, 0x26)  # Wrap focus from Resume to Quit.
        press_windows_key(handle, 0x0D)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
