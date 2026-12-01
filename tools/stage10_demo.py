"""Create and profile an ordinary editable The Last Room project."""

import argparse
from pathlib import Path
from statistics import median
from time import perf_counter

from loreengine.assets.project import Project, _atomic_json, read_json
from loreengine.gameplay.room import make_room
from loreengine.gameplay.scenes import project_graph
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import Atmosphere


def create(directory, *, name="The Last Room"):
    template = Path(__file__).resolve().parents[1] / "examples/narrative/room_story.json"
    story = read_json(template)
    story["chapters"]["maintenance"]["title"] = "The Last Room | Maintenance"
    story["nodes"]["find_key"]["subtitle"] = "The corridor is sealed. Find the brass key."
    scene = make_room()
    scene.add_component(scene.create("Maintenance air").id, Atmosphere((0.21, 0.28, 0.33), 0.055, 0.9))
    project = Project.create(directory, scene, name=name)
    graph = project_graph(project, story)
    project.save(scene)
    _atomic_json(project.resolve("story.json"), graph.document)
    return project


def profile(project, samples=60):
    elapsed = []
    size = (960, 640)
    with Runtime(project.scene, project=project, offscreen_size=size, camera_controls=False,
                 sync_video=False) as runtime:
        runtime.view_camera.setPosHpr(runtime.scene_root, 0, -3.7, 1.7, 0, -5, 0)
        for _ in range(5):
            runtime.render_texture()
        for _ in range(samples):
            start = perf_counter()
            frame = runtime.render_texture()
            if frame is None or not frame.hasRamImage():
                raise RuntimeError("demo did not produce a rendered frame")
            elapsed.append((perf_counter() - start) * 1000)
        return {"size": list(size), "samples": samples, "median_ms": round(median(elapsed), 3),
                "max_ms": round(max(elapsed), 3), "renderer": runtime.window.getGsg().getDriverRenderer()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--profile", type=Path, metavar="OUTPUT_JSON")
    args = parser.parse_args()
    if args.profile:
        result = profile(Project.open(args.directory))
        _atomic_json(args.profile, result)
        print(result)
    else:
        print(create(args.directory).root / "project.json")


if __name__ == "__main__":
    main()
