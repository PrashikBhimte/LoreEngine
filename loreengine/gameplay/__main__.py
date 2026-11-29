"""Launch the standalone first-person room."""

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from panda3d.core import TextNode, WindowProperties

from loreengine.runtime.backend import Runtime

from .room import make_room, prepare_audio
from .session import RoomSession
from .window import GameWindow


TITLE = "LoreEngine | Stage 05 First-person Room"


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


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    scene = make_room()
    with TemporaryDirectory(prefix="lore-room-") as temporary:
        project, cues = prepare_audio(Path(temporary), scene)
        with Runtime(scene, project=project, camera_controls=False) as runtime:
            props = WindowProperties()
            props.setTitle(TITLE)
            runtime.window.requestProperties(props)
            add_signs(runtime.scene_root)
            session = RoomSession(runtime, cues)
            try:
                window = GameWindow(session)
                try:
                    runtime.run()
                finally:
                    window.close()
            finally:
                session.close()


if __name__ == "__main__":
    main()
