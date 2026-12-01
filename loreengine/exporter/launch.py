"""Frozen entry point. Load only the staged game and approved sources."""

import logging
import os
from pathlib import Path
import sys
from uuid import UUID

from loreengine.assets.project import read_json
from loreengine.gameplay.__main__ import run_game
from loreengine.gameplay.loading import GameSource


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
        size = tuple(config["resolution"])
        startup = config["startup"]
        if config["fullscreen"]:
            logging.info("Starting %s in borderless fullscreen", startup)
        else:
            logging.info("Starting %s at %d x %d", startup, *size)
        source = GameSource(startup, root=root / "game", approvals=config["sources"], save_dir=data,
                            cue_root=None if startup == "scene" else root / "cues", identity=(scene_id, project_id),
                            menus=True, notice_root=root / "licenses")
        run_game(source, window_title=config["title"], window_size=size, fullscreen=config["fullscreen"])
    except Exception:
        logging.exception("Standalone startup or gameplay failed")
        raise


if __name__ == "__main__":
    main()
