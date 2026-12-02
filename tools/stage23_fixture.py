"""Create a second project with an editable scripted interaction for Stage 23 manual checks."""

import argparse
from dataclasses import replace
from pathlib import Path

from loreengine.assets.presentation import Presentation
from loreengine.editor.screen_layout import starter
from loreengine.gameplay.room import DOOR
from loreengine.runtime.components import ScriptBinding

from .stage10_demo import create


def build(directory):
    project = create(directory, name="Signal Room")
    relative = "scripts/signal_terminal.py"
    source = Path(__file__).resolve().parents[1] / "examples/scripts/signal_terminal.py"
    destination = project.resolve(relative)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(source.read_bytes())
    project.scene.add_component(DOOR, ScriptBinding(relative))
    project.settings = replace(project.settings, walk_speed=4.5, interaction_range=3.0, world_signs=False)
    project.save(project.scene)
    Presentation(story_layouts=(("script", starter("script")),)).write(project)
    return project, destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    project, source = build(args.directory)
    print(project.root / "project.json")
    print(source)


if __name__ == "__main__":
    main()
