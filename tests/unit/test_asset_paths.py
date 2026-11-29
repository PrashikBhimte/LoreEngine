import sys

import pytest

from loreengine.assets.paths import resolve_asset_path


@pytest.mark.parametrize("path", [
    "../cube.glb", "assets/../cube.glb", "/assets/cube.glb", "C:/cube.glb",
    "assets\\cube.glb", "assets//cube.glb", "./cube.glb", "assets/cube.glb:stream",
    "assets/NUL.glb", "assets/COM¹.glb", "assets/cube.glb.", "",
])
def test_rejects_nonportable_paths(tmp_path, path):
    with pytest.raises(ValueError, match="invalid project-relative asset path"):
        resolve_asset_path(tmp_path, path)


def test_resolves_existing_and_missing_assets_after_relocation(tmp_path):
    project = tmp_path / "original"
    assets = project / "assets"
    assets.mkdir(parents=True)
    asset_path = "assets/sample.glb"
    (assets / "sample.glb").write_bytes(b"relative path test")
    assert resolve_asset_path(project, asset_path).is_file()
    assert not resolve_asset_path(project, "assets/missing.glb").exists()
    relocated = project.rename(tmp_path / "relocated")
    assert resolve_asset_path(relocated, asset_path).read_bytes() == b"relative path test"


def test_directory_link_cannot_escape_project(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "cube.glb").touch()
    link = project / "linked"
    try:
        if sys.platform == "win32":
            from _winapi import CreateJunction

            CreateJunction(str(outside), str(link))
        else:
            link.symlink_to(outside, target_is_directory=True)
    except PermissionError as exc:
        pytest.skip(f"directory link creation is unavailable: {exc.strerror}")
    with pytest.raises(ValueError, match="escapes project"):
        resolve_asset_path(project, "linked/cube.glb")
