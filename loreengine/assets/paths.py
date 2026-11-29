"""Portable path rules for assets stored inside a project."""

from pathlib import Path
import re


_INVALID_CHARACTER = re.compile(r'[\x00-\x1f<>:"\\|?*]')
_RESERVED_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])", re.IGNORECASE)


def resolve_asset_path(root: Path, relative: str) -> Path:
    """Resolve a forward-slash asset path without allowing project escape.

    Missing files can resolve here so callers can report a missing asset
    separately from an invalid path.
    """
    if not isinstance(relative, str):
        raise TypeError("asset path must be a string")
    parts = relative.split("/")
    for part in parts:
        stem = part.partition(".")[0].rstrip(" ")
        if (not part or part in {".", ".."} or part.endswith((" ", "."))
                or _INVALID_CHARACTER.search(part) or _RESERVED_DEVICE.fullmatch(stem)):
            raise ValueError(f"invalid project-relative asset path: {relative!r}")

    project = root.resolve()
    result = project.joinpath(*parts).resolve()
    if result == project or not result.is_relative_to(project):
        raise ValueError(f"asset path escapes project: {relative!r}")
    return result
