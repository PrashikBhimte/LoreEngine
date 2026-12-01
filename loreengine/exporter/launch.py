"""Frozen entry point. Load only the staged game and approved sources."""

import logging
import os
from pathlib import Path
import sys
from uuid import UUID

from loreengine.assets.project import Project, read_json
from loreengine.gameplay.__main__ import approved_room_sources, run_game
from loreengine.gameplay.story_mode import SCENES
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import Runtime


def main():
    root = Path(sys.executable).resolve().parent
    config = read_json(root / "game.json")
    scene_id = UUID(config["id"])
    project_id = UUID(config.get("project_id", config["id"]))
    data = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "LoreEngine" / str(project_id)
    data.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, filename=data / "runtime.log", encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        project = Project.open(root / "game")
        if project.scene_id != scene_id or project.project_id != project_id:
            raise ValueError("the staged game does not match its startup configuration")
        size = tuple(config["resolution"])
        sources = approved_room_sources(project, config["sources"])
        if project.settings.fullscreen:
            logging.info("Starting %s in borderless fullscreen", config["startup"])
        else:
            logging.info("Starting %s at %d x %d", config["startup"], *size)
        if config["startup"] == "scene":
            with Runtime(project.scene, project=project, window_size=size, window_title=project.name) as runtime:
                runtime.enable_scripts(project.scene, sources)
                runtime.run()
        else:
            audio = Project.open(root / "cues")
            cues = {item.name: item.id for item in audio.assets.values()}
            for name in ("key", "door", "switch"):
                if name not in cues:
                    raise ValueError(f"missing standalone audio cue: {name}")
                audio.path(cues[name], "audio")
            graph = Graph(read_json(project.resolve("story.json")), SCENES) if config["startup"] == "story" else None
            run_game(audio, cues, Story(graph) if graph else None, StorySlot(data, graph) if graph else None,
                     room_project=project, sources=sources, window_size=size)
    except Exception:
        logging.exception("Standalone startup or gameplay failed")
        raise


if __name__ == "__main__":
    main()
