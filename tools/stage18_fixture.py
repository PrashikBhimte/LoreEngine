"""Build an integrated editable V2 demo and a separate prefab reuse project."""

import argparse
from dataclasses import replace
from math import pi, sin
from pathlib import Path
import struct
import wave

from panda3d.core import Filename, PNMImage

from loreengine.assets.prefab_package import export_prefab, import_prefab
from loreengine.assets.presentation import Presentation
from loreengine.assets.project import Project, Provenance
from loreengine.editor.screen_layout import starter
from loreengine.gameplay.room import make_room
from loreengine.runtime.components import ModelAsset, ScriptBinding
from loreengine.runtime.scene import Scene, Transform
from loreengine.sdk.source import read_source
from tools.stage03_fixture import generate
from tools.stage10_demo import create


def build(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    project = create(root / "demo", name="The Last Room V2")
    origin = Provenance("LoreEngine", "tools/stage18_fixture.py", "Generated fixture", "Redistribution allowed",
                        reusable=True)
    art_root = root / "artwork"
    art_root.mkdir()
    artwork = {}
    for name, color in (("opening", (0.54, 0.28, 0.14)), ("menu", (0.14, 0.40, 0.34)),
                        ("loading", (0.17, 0.30, 0.52))):
        image = PNMImage(640, 360)
        image.fill(*color)
        path = art_root / f"{name}.png"
        if not image.write(Filename.fromOsSpecific(str(path))):
            raise OSError(f"Could not write {path}")
        artwork[f"{name}_art"] = project.import_asset(path, origin).id
    asset_source = root / "source-assets"
    generate(asset_source)
    model = project.import_asset(asset_source / "pyramid.glb", origin)
    group = project.scene.create("Evidence display")
    prop = project.scene.create("Evidence pyramid", parent=group.id)
    project.scene.set_transform(prop.id, Transform((1.6, 1.0, 0.7)))
    project.scene.add_component(prop.id, ModelAsset(model.id))
    prefab_scene = Scene()
    bundle = prefab_scene.create("Evidence display")
    bundle_prop = prefab_scene.create("Evidence pyramid", parent=bundle.id)
    prefab_scene.add_component(bundle_prop.id, ModelAsset(model.id))
    prefab = project.add_prefab("Evidence display", prefab_scene, origin)
    package = export_prefab(project, prefab.id, root / "evidence-package")
    reuse = Project.create(root / "reuse", make_room(), name="Evidence Reuse")
    imported, _ = import_prefab(reuse, package / "prefab-package.json")
    reuse.save(reuse.scene)
    audio_path = root / "music.wav"
    rate, count = 16000, 2 * 16000
    with wave.open(str(audio_path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        samples = (int(3300 * sin(2 * pi * 220 * index / rate)) for index in range(count))
        stream.writeframes(struct.pack(f"<{count}h", *samples))
    music = project.import_asset(audio_path, origin)
    script = project.resolve("scripts/ambient_music.py")
    script.parent.mkdir(exist_ok=True)
    script.write_text(
        "from uuid import UUID\nfrom loreengine.sdk import Behaviour, exposed\n\n"
        "class Script(Behaviour):\n"
        "    music_id = exposed('')\n"
        "    def on_start(self, context):\n"
        "        self.context = context\n"
        "        context.play_music(UUID(self.music_id), loop=True)\n"
        "    def on_stop(self):\n"
        "        self.context.stop_music()\n", encoding="utf-8")
    ambient = next(item for item in project.scene.entities() if item.name == "Ambient")
    project.scene.add_component(ambient.id, ScriptBinding("scripts/ambient_music.py", (("music_id", str(music.id)),)))
    project.settings = replace(project.settings, version="2.0.0", developer="LoreEngine", walk_speed=4.0)
    project.save(project.scene)
    presentation = Presentation(opening_enabled=True, opening_title="The Last Room V2",
                                opening_text="A maintenance call after midnight.", menu_title="The Last Room V2",
                                menu_text="Choose a route through the room.", loading_title="Entering the room",
                                settings_title="Player Settings", autosave="chapter_entry", manual_slot_count=4,
                                opening_layout=starter("opening"), menu_layout=starter("menu"),
                                route_layouts=tuple((key, starter(key)) for key in
                                                    ("settings", "display_confirm", "pause", "loading",
                                                     "load_error", "save", "load", "overwrite", "about",
                                                     "credits", "licenses", "notice_error")),
                                story_layouts=tuple((key, starter(key)) for key in ("hud", "choice", "ending", "note")),
                                **artwork)
    presentation.write(project)
    approved = read_source(project, "scripts/ambient_music.py")
    return project, reuse, imported, approved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    project, reuse, imported, approved = build(args.directory)
    print(f"Demo project: {project.root / 'project.json'}")
    print(f"Reuse project: {reuse.root / 'project.json'}")
    print(f"Prefab package: {args.directory.resolve() / 'evidence-package/prefab-package.json'}")
    print(f"Imported prefab: {imported.id}")
    print(f"Review script: {approved.path} (SHA-256 {approved.digest})")


if __name__ == "__main__":
    main()
