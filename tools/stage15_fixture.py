"""Create Stage 15 authoring and transition failure projects for manual verification."""

import argparse
from pathlib import Path
from uuid import uuid4

from loreengine.assets.project import Provenance, _atomic_json, read_json
from loreengine.gameplay.scenes import dispatch_id
from loreengine.runtime.components import ModelAsset
from loreengine.runtime.scene import Transform
from tools.stage03_fixture import generate
from tools.stage10_demo import create


def retry_fixture(project, source_dir):
    generate(source_dir)
    model = project.import_asset(source_dir / "pyramid.glb", Provenance(
        "LoreEngine", "tools/stage03_fixture.py", "docs/stages/03-fixture-license.md", "Redistribution allowed",
    ))
    scene_id = dispatch_id(project)
    scene = project.scenes[scene_id].scene
    pyramid = scene.create("Dispatch pyramid")
    scene.add_component(pyramid.id, ModelAsset(model.id))
    scene.set_transform(pyramid.id, Transform((1.5, 1.1, 0.1)))
    project.save(scene, scene_id=scene_id)
    return project.path(model.id, "model"), pyramid.id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    suffix = uuid4().hex[:6]
    authoring = create(root / "authoring", name=f"The Last Room {suffix}")
    missing = create(root / "missing-target", name=f"Missing Destination {suffix}")
    story = read_json(missing.resolve("story.json"))
    story["chapters"]["dispatch"]["scene"] = str(uuid4())
    _atomic_json(missing.resolve("story.json"), story)
    retry = create(root / "retry", name=f"Dispatch Retry {suffix}")
    model, _ = retry_fixture(retry, root / "source-assets")
    print(f"Authoring project: {authoring.resolve('project.json')}")
    print(f"Missing-destination project: {missing.resolve('project.json')}")
    print(f"Retry project: {retry.resolve('project.json')}")
    print(f"Move this file temporarily during the retry check: {model}")


if __name__ == "__main__":
    main()
