"""Create a Stage 08 scratch room for authoring or validation practice."""

import argparse
from pathlib import Path

from loreengine.assets.project import Project, _atomic_json, read_json
from loreengine.gameplay.room import make_room


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--broken", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "examples" / "narrative" / "room_story.json"
    data = read_json(source)
    if args.broken:
        data["nodes"]["find_key"]["events"]["key_collected"] = "missing_node"
    project = Project.create(args.directory, make_room())
    _atomic_json(project.resolve("story.json"), data)
    print(project.root / "project.json")


if __name__ == "__main__":
    main()
