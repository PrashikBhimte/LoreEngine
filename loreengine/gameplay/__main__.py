"""Launch the standalone first-person room."""

import argparse
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from panda3d.core import TextNode

from loreengine.assets.project import Project, read_json
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import Atmosphere, ScriptBinding
from loreengine.sdk.source import read_source

from .room import DOOR, is_room_scene, make_room, prepare_audio
from .session import RoomSession
from .story_mode import SCENES, StoryWindow, load_slot
from .window import GameWindow


TITLE = "LoreEngine | Stage 05 First-person Room"
STORY_TITLE = "LoreEngine | Stage 06 Narrative Room"
DEFAULT_GRAPH = Path(__file__).resolve().parents[2] / "examples" / "narrative" / "room_story.json"


def add_signs(root):
    for label, position, scale in (
        ("EXIT", (0, 4.80, 2.88), 0.23),
        ("SWITCH", (3.60, 4.74, 1.92), 0.11),
        ("NOTE", (2.55, 0.46, 0.90), 0.12),
        ("KEY", (-2.80, -0.84, 0.92), 0.13),
    ):
        text = TextNode(label)
        text.setText(label)
        text.setAlign(TextNode.ACenter)
        text.setTextColor(0.97, 0.78, 0.43, 1)
        sign = root.attachNewNode(text)
        sign.setPos(*position)
        sign.setScale(scale)


def run_game(project, cues, story=None, slot=None, saved=None, *, room_project=None, sources=None,
             debug=False, window_size=(1024, 720), window_title=None):
    checkpoint = False
    title = window_title or (room_project.name if room_project is not None else
                             STORY_TITLE if story is not None else TITLE)
    while True:
        scene_id = story.scene if story is not None else "room"
        scene = (room_project or project).scene if scene_id == "room" else SCENES[scene_id]()
        if scene_id != "room" and room_project is not None:
            atmosphere = next((item for entity in room_project.scene.entities()
                               for item in room_project.scene.components(entity.id)
                               if isinstance(item, Atmosphere)), None)
            if atmosphere is not None:
                scene.add_component(scene.create("Atmosphere").id, atmosphere)
        scripted_door = any(isinstance(item, ScriptBinding) for item in scene.components(DOOR)) if scene_id == "room" else False
        with Runtime(scene, project=room_project or project, camera_controls=False, window_size=window_size,
                     window_title=title) as runtime:
            if scene_id == "room":
                add_signs(runtime.scene_root)
            session = RoomSession(runtime, cues, scene=scene_id, saved=saved, audio_project=project,
                                  scripted_door=scripted_door)
            try:
                if sources and scene_id == "room":
                    runtime.enable_scripts(scene, sources)
                window = StoryWindow(session, story, slot, debug=debug) if story is not None else GameWindow(session)
                try:
                    if checkpoint:
                        window.save(checkpoint=True)
                    runtime.run()
                finally:
                    window.close()
            finally:
                runtime.disable_scripts()
                session.close()
        if story is None or window.pending is None:
            break
        story, saved, checkpoint = window.pending


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story", type=Path, nargs="?", const=DEFAULT_GRAPH)
    parser.add_argument("--save-dir", type=Path, default=Path("build/story-demo"))
    parser.add_argument("--resume", action="store_true", help="Load the saved story or recover its checkpoint.")
    parser.add_argument("--room-project", type=Path)
    parser.add_argument("--debug-story", action="store_true")
    parser.add_argument("--approved-source", action="append", default=[], metavar="PATH=DIGEST")
    args = parser.parse_args()
    if (args.resume or args.debug_story) and args.story is None:
        parser.error("--resume and --debug-story require --story")
    room_project, sources = None, {}
    if args.room_project is not None:
        if args.room_project.name != "project.json":
            parser.error("--room-project requires a room project.json")
        try:
            room_project = Project.open(args.room_project.parent)
            if args.story is not None and args.story.resolve() != room_project.resolve("story.json"):
                raise ValueError("room project requires its own story.json")
            if not is_room_scene(room_project.scene):
                raise ValueError("project does not contain the expected first-person room")
            approved = dict(item.rsplit("=", 1) for item in args.approved_source)
            sources = approved_room_sources(room_project, approved)
        except (OSError, ValueError, KeyError, SyntaxError) as exc:
            parser.error(f"could not open room project: {exc}")
    story, slot, saved = None, None, None
    if args.story is not None:
        try:
            graph = Graph(read_json(args.story), SCENES)
        except (OSError, ValueError) as exc:
            parser.error(f"invalid story {args.story}: {exc}")
        for warning in graph.warnings:
            logging.warning("%s", warning)
        slot = StorySlot(args.save_dir, graph)
        story = Story(graph)
        if args.resume:
            try:
                story, saved = load_slot(slot)
            except (OSError, ValueError) as exc:
                logging.warning("Could not load story save: %s. Trying chapter checkpoint.", exc)
                try:
                    story, saved = load_slot(slot, checkpoint=True)
                except (OSError, ValueError) as recovery_error:
                    parser.error(f"could not load chapter checkpoint: {recovery_error}")
                logging.info("Resumed chapter checkpoint")
    with TemporaryDirectory(prefix="lore-room-") as temporary:
        project, cues = prepare_audio(Path(temporary), make_room())
        run_game(project, cues, story, slot, saved, room_project=room_project, sources=sources, debug=args.debug_story)


def approved_room_sources(project, approvals):
    sources = {}
    for entity in project.scene.entities():
        for item in project.scene.components(entity.id):
            if isinstance(item, ScriptBinding) and item.path not in sources:
                source = read_source(project, item.path)
                if approvals.get(item.path) != source.digest:
                    raise ValueError(f"source was not approved for room play: {item.path}")
                sources[item.path] = source
    return sources


if __name__ == "__main__":
    main()
