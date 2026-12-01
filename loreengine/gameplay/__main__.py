"""Launch the standalone first-person room."""

import argparse
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from loreengine.assets.paths import resolve_asset_path
from loreengine.assets.project import Project, read_json
from loreengine.narrative.story import Graph
from loreengine.runtime.backend import Runtime

from .loading import GameSource, LoadingGame
from .room import make_room, prepare_audio
from .scenes import SCENES, approved_room_sources


TITLE = "LoreEngine | Stage 05 First-person Room"
STORY_TITLE = "LoreEngine | Stage 06 Narrative Room"
DEFAULT_GRAPH = Path(__file__).resolve().parents[2] / "examples" / "narrative" / "room_story.json"


def run_game(source, *, debug=False, window_size=None, window_title=None, fullscreen=False):
    title = window_title or (STORY_TITLE if source.startup == "story" else TITLE)
    with Runtime(None, camera_controls=source.startup == "scene", window_size=window_size,
                 window_title=title, fullscreen=fullscreen) as runtime:
        game = LoadingGame(runtime, source, debug=debug)
        try:
            runtime.run()
        finally:
            game.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story", type=Path, nargs="?", const=DEFAULT_GRAPH)
    parser.add_argument("--save-dir", type=Path, default=Path("build/story-demo"))
    parser.add_argument("--resume", action="store_true", help="Load the saved story or recover its checkpoint.")
    parser.add_argument("--room-project", type=Path)
    parser.add_argument("--debug-story", action="store_true")
    parser.add_argument("--approved-source", action="append", default=[], metavar="PATH=DIGEST")
    parser.add_argument("--launch-metadata", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if (args.resume or args.debug_story) and args.story is None:
        parser.error("--resume and --debug-story require --story")
    root = name = size = identity = graph = None
    fullscreen = False
    approvals = {}
    if args.room_project is not None:
        if args.room_project.name != "project.json":
            parser.error("--room-project requires a room project.json")
        try:
            root = args.room_project.parent.resolve()
            if args.story is not None and args.story.resolve() != resolve_asset_path(root, "story.json"):
                raise ValueError("room project requires its own story.json")
            if args.launch_metadata is None:
                manifest = read_json(resolve_asset_path(root, "project.json"))
                scene_id = UUID(manifest["scene"]["scene_id"])
                name, project_id = Project._identity(manifest, scene_id)
                identity = scene_id, project_id
                settings = Project._read_settings(manifest)
                name, size, fullscreen = name or root.name, settings.resolution, settings.fullscreen
            else:
                name, width, height, fullscreen, scene_id, project_id = json.loads(args.launch_metadata)
                size = width, height
                identity = UUID(scene_id), UUID(project_id)
            approvals = dict(item.rsplit("=", 1) for item in args.approved_source)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.error(f"could not open room project: {exc}")
    if args.story is not None and root is None:
        try:
            graph = Graph(read_json(args.story), SCENES)
        except (OSError, ValueError) as exc:
            parser.error(f"invalid story {args.story}: {exc}")
    with TemporaryDirectory(prefix="lore-room-") as temporary:
        audio, cues = prepare_audio(Path(temporary), make_room())
        source = GameSource("story" if args.story is not None else "room", root=root, approvals=approvals,
                            save_dir=args.save_dir, graph=graph, resume=args.resume, audio=audio, cues=cues,
                            identity=identity, menus=True,
                            notice_root=Path(__file__).resolve().parents[2] / "licenses")
        run_game(source, debug=args.debug_story, window_title=name, window_size=size, fullscreen=fullscreen)


if __name__ == "__main__":
    main()
