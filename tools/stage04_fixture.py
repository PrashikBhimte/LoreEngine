"""Create a fresh project with a copy of the Stage 04 rotation example."""

import argparse
from pathlib import Path
import shutil

from loreengine.assets.project import Project
from loreengine.runtime.demo import make_demo_scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    project = Project.create(args.directory, make_demo_scene())
    destination = project.resolve("scripts/rotate.py")
    destination.parent.mkdir()
    example = Path(__file__).resolve().parents[1] / "examples" / "rotate.py"
    shutil.copyfile(example, destination)
    print(f"Project: {project.root / 'project.json'}")
    print(f"Script: {destination}")


if __name__ == "__main__":
    main()
