"""Create the Stage 07 scratch room project."""

import argparse
from pathlib import Path
from shutil import copyfile

from loreengine.assets.project import Project
from loreengine.gameplay.room import make_room


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    project = Project.create(args.directory, make_room())
    story = Path(__file__).resolve().parents[1] / "examples" / "narrative" / "room_story.json"
    copyfile(story, project.resolve("story.json"))
    print(project.root / "project.json")


if __name__ == "__main__":
    main()
