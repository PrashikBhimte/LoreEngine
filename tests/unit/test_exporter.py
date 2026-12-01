import sys

import pytest

from loreengine.assets.project import Project, Provenance, read_json
from loreengine.exporter.build import (
    PUBLISH_RETRY_DELAYS, SYSTEM_VC_DLLS, build, external_imports, preflight, publish_payload, read_icon,
    stage_project, use_system_vc_runtime,
)
from loreengine.exporter.inventory import digest, inventory, require_review
from loreengine.gameplay.room import DOOR, make_room, prepare_audio
from loreengine.runtime.components import ScriptBinding


def test_preflight_and_stage_exact_sources_and_assets(tmp_path):
    scene = make_room()
    script = "scripts/door.py"
    scene.add_component(DOOR, ScriptBinding(script))
    project = Project.create(tmp_path / "room", scene)
    path = project.resolve(script)
    path.parent.mkdir()
    # The test verifies bytes and syntax without running project code.
    path.write_text("from loreengine.sdk import Behaviour\nclass Script(Behaviour):\n    pass\n", encoding="utf-8")
    approvals = {script: digest(path)}
    with pytest.raises(ValueError, match="not approved"):
        preflight(project.root, "room", (960, 640), {})
    with pytest.raises(ValueError, match="resolution"):
        preflight(project.root, "room", (5, 640), approvals)
    wav = tmp_path / "tone.wav"
    generated, cues = prepare_audio(tmp_path / "tones", make_room())
    wav.write_bytes(generated.path(cues["key"], "audio").read_bytes())
    record = project.import_asset(wav, Provenance("Fixture", "generated", "fixture license", "test"))
    project.save(scene)
    loaded, sources = preflight(project.root, "room", (960, 640), approvals)
    staged = tmp_path / "staged"
    staged.mkdir()
    stage_project(loaded, sources, "room", (960, 640), staged)
    bundled = Project.open(staged / "game")
    assert bundled.resolve(script).read_bytes() == path.read_bytes()
    assert bundled.path(record.id, "audio").read_bytes() == wav.read_bytes()
    assert read_json(staged / "game.json")["resolution"] == [960, 640]
    reopened_cues = Project.open(staged / "cues")
    assert {record.name for record in reopened_cues.assets.values()} == {"key", "door", "switch"}
    path.write_text("pass\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not approved"):
        preflight(project.root, "room", (960, 640), approvals)
    project.path(record.id, "audio").unlink()
    with pytest.raises(ValueError, match="missing audio"):
        preflight(project.root, "room", (960, 640), approvals)


def test_failed_export_preserves_previous_output(tmp_path):
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "prior"
    sentinel.write_text("previous build", encoding="utf-8")
    with pytest.raises(ValueError, match="new output folder|requires Windows"):
        build(tmp_path / "room", output)
    assert sentinel.read_text(encoding="utf-8") == "previous build"


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows directory rename semantics")
@pytest.mark.parametrize("lock_result", ["released", "persistent", "destination created"])
def test_publish_handles_native_directory_lock(tmp_path, monkeypatch, lock_result):
    payload = tmp_path / "payload"
    payload.mkdir()
    member = payload / "game.json"
    member.write_bytes(b"completed build")
    output = tmp_path / "Named game"
    log = tmp_path / "build.log"
    delays = []
    with member.open("rb") as locked:
        def wait_for_lock(delay):
            assert not output.exists()
            delays.append(delay)
            if lock_result != "persistent":
                locked.close()
            if lock_result == "destination created":
                output.mkdir()
                (output / "previous.txt").write_bytes(b"other build")

        monkeypatch.setattr("loreengine.exporter.build.sleep", wait_for_lock)
        if lock_result == "released":
            publish_payload(payload, output, log)
            assert (output / member.name).read_bytes() == b"completed build"
            assert not payload.exists()
        elif lock_result == "persistent":
            with pytest.raises(OSError, match="Windows denied access.*build.log"):
                publish_payload(payload, output, log)
            assert not output.exists() and member.exists()
        else:
            with pytest.raises(ValueError, match="already exists"):
                publish_payload(payload, output, log)
            assert (output / "previous.txt").read_bytes() == b"other build"
            assert member.exists()
    assert delays == list(PUBLISH_RETRY_DELAYS if lock_result == "persistent" else PUBLISH_RETRY_DELAYS[:1])
    assert "[WinError 5]" in log.read_text(encoding="utf-8")


def test_invalid_game_icon_is_rejected(tmp_path):
    icon = tmp_path / "bad.png"
    icon.write_bytes(b"not an image")
    with pytest.raises(ValueError, match="valid PNG"):
        read_icon(icon)
    icon.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x20\x00\x00\x00\x21")
    with pytest.raises(ValueError, match="square"):
        read_icon(icon)


def test_clearance_binds_every_file_and_native_notice(tmp_path):
    license_file = tmp_path / "licenses" / "example.txt"
    license_file.parent.mkdir()
    license_file.write_text("fixture", encoding="utf-8")
    records = inventory(tmp_path)
    records.append({"path": "game.dll", "sha256": "a" * 64, "imports": []})
    clearance = {"reviewer": "Test fixture", "files": {entry["path"]: entry["sha256"] for entry in records},
                 "native": {"game.dll": {"version": "1", "origin": "fixture", "license": "fixture",
                                         "notice": "licenses/example.txt"}}}
    assert require_review(records, clearance) == clearance["native"]
    with pytest.raises(ValueError, match="every native file"):
        require_review(records, clearance | {"native": {}})
    records[-1]["sha256"] = "b" * 64
    with pytest.raises(ValueError, match="exact export payload"):
        require_review(records, clearance)


def test_system_vc_profile_omits_only_the_declared_runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("SystemRoot", str(tmp_path / "empty-windows"))
    for name in ("MSVCP140.dll", "VCRUNTIME140_1.dll", "api-ms-win-crt-math-l1-1-0.dll", "cg.dll"):
        (tmp_path / name).touch()
    assert use_system_vc_runtime(tmp_path) == [
        "api-ms-win-crt-math-l1-1-0.dll", "msvcp140.dll", "vcruntime140_1.dll",
    ]
    assert (tmp_path / "cg.dll").exists()
    assert "directly from Microsoft" in (tmp_path / "WINDOWS-PREREQUISITES.txt").read_text(encoding="utf-8")
    imports = [{"path": "game.exe", "imports": ["msvcp140.dll", "unexpected.dll"]}]
    assert external_imports(imports, prerequisite=SYSTEM_VC_DLLS) == ["unexpected.dll"]
