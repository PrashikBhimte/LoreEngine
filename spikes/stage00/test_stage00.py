from importlib.metadata import distribution
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parent


def test_imports_and_pins():
    import gltf
    from panda3d.bullet import BulletWorld
    from panda3d.core import PandaSystem
    from PySide6.QtCore import qVersion

    assert gltf.load_model
    assert BulletWorld().getNumRigidBodies() == 0
    assert PandaSystem.getVersionString() == "1.10.16"
    assert qVersion() == "6.8.3"
    for line in (ROOT / "requirements-dev.txt").read_text().splitlines()[1:]:
        package, version = line.split("==")
        assert distribution(package).version == version


def test_glb_triangle(tmp_path):
    import gltf
    from panda3d.core import NodePath

    positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    model = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{
            "bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
            "min": [0, 0, 0], "max": [1, 1, 0],
        }],
        "bufferViews": [{"buffer": 0, "byteLength": len(positions), "target": 34962}],
        "buffers": [{"byteLength": len(positions)}],
    }
    data = json.dumps(model).encode()
    data += b" " * (-len(data) % 4)
    chunks = struct.pack("<I4s", len(data), b"JSON") + data
    chunks += struct.pack("<I4s", len(positions), b"BIN\x00") + positions
    fixture = tmp_path / "triangle.glb"
    fixture.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)
    imported = NodePath(gltf.load_model(str(fixture))).find("**/+GeomNode")
    assert not imported.isEmpty()
    assert imported.node().getGeom(0).getVertexData().getNumRows() == 3


@pytest.mark.parametrize("name", ["panda3d", "panda3d-gltf", "PySide6-Essentials", "shiboken6", "pytest", "setuptools"])
def test_installed_license_evidence(name):
    package = distribution(name)
    licenses = [
        package.locate_file(path)
        for path in package.files or ()
        if ".dist-info" in str(path) and "license" in path.name.lower()
    ]
    assert any(path.is_file() and path.stat().st_size for path in licenses), name


@pytest.mark.skipif(sys.platform != "win32", reason="Windows target")
def test_native_and_invalid_argument():
    for argument, expected in [("--check", 0), ("--invalid", 2)]:
        result = subprocess.run(
            [sys.executable, str(ROOT / "probe.py"), argument],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == expected, result.stdout + result.stderr
        if not expected:
            assert "Native window, asset and dynamic behavior verified" in result.stdout


@pytest.mark.skipif(sys.platform != "win32", reason="Windows target")
@pytest.mark.parametrize("escape_target", ["editor", "viewport"])
def test_qt_embedding(escape_target):
    from panda3d.core import GraphicsBuffer
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QLineEdit
    from qt_probe import Host

    app = QApplication.instance() or QApplication([])
    host = Host()
    try:
        host.start()
        assert isinstance(host.base.win, GraphicsBuffer)
        host.show()
        host.activateWindow()
        app.processEvents()
        for width, height in [(1240, 825), (500, 370), (900, 680), (640, 500)]:
            host.resize(width, height)
            app.processEvents()
            presented = host.viewport.grab().toImage()
            center = presented.pixelColor(presented.rect().center())
            assert center.green() > center.red() + 50
            assert center.green() > center.blue() + 25
            assert host.findChildren(QLineEdit) == [host.editor]
            assert host.editor.geometry().top() > host.viewport.geometry().bottom()

        before = host.viewport.frame
        QTest.mouseClick(host.viewport, Qt.MouseButton.LeftButton)
        assert host.viewport.hasFocus()
        QTest.keyClick(host.viewport, Qt.Key.Key_Space)
        assert host.mesh.getH() == 15
        assert host.viewport.frame != before

        QTest.mouseClick(host.editor, Qt.MouseButton.LeftButton)
        assert host.editor.hasFocus()
        QTest.keyClicks(host.editor, "alpha beta")
        assert host.editor.text() == "alpha beta"
        assert host.mesh.getH() == 15
        if escape_target == "viewport":
            QTest.mouseClick(host.viewport, Qt.MouseButton.LeftButton)
        QTest.keyClick(getattr(host, escape_target), Qt.Key.Key_Escape)
        app.processEvents()
        assert not host.isVisible()
        assert host.base is None
    finally:
        host.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows target")
def test_packaged_runtime(tmp_path):
    import shutil

    build = ROOT / "build" / "win_amd64"
    assert build.is_dir(), "Run setup.py build_apps before pytest"
    clean = tmp_path / "standalone"
    shutil.copytree(build, clean)
    unrelated = tmp_path / "working"
    unrelated.mkdir()
    assert not any("pyside" in path.name.lower() or path.name.startswith("Qt6") for path in clean.rglob("*"))
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    result = subprocess.run(
        [str(clean / "loreengine-stage00.exe"), "--check"],
        cwd=unrelated, env=env, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Native window, asset and dynamic behavior verified" in result.stdout
    (clean / "sample.txt").unlink()
    missing = subprocess.run(
        [str(clean / "loreengine-stage00.exe"), "--check"],
        cwd=unrelated, env=env, capture_output=True, text=True, timeout=30,
    )
    assert missing.returncode != 0
    assert "sample.txt" in missing.stderr
