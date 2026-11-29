"""Launch the standalone first-person room."""

import argparse
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from panda3d.core import TextNode, WindowProperties

from loreengine.assets.project import read_json
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import Runtime

from .room import make_room, prepare_audio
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


def run_game(project, cues, story=None, slot=None, saved=None):
    checkpoint = False
    while True:
        scene_id = story.scene if story is not None else "room"
        scene = SCENES[scene_id]() if story is not None else project.scene
        with Runtime(scene, project=project, camera_controls=False) as runtime:
            props = WindowProperties()
            props.setTitle(STORY_TITLE if story is not None else TITLE)
            runtime.window.requestProperties(props)
            if scene_id == "room":
                add_signs(runtime.scene_root)
            session = RoomSession(runtime, cues, scene=scene_id, saved=saved)
            try:
                window = StoryWindow(session, story, slot) if story is not None else GameWindow(session)
                try:
                    if checkpoint:
                        window.save(checkpoint=True)
                    runtime.run()
                finally:
                    window.close()
            finally:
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
    args = parser.parse_args()
    if args.resume and args.story is None:
        parser.error("--resume requires --story")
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
        run_game(project, cues, story, slot, saved)


if __name__ == "__main__":
    main()
