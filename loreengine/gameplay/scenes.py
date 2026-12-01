"""Resolve story destinations against the authored project scene catalog."""

from dataclasses import replace
from uuid import uuid5

from loreengine.narrative.story import Graph
from loreengine.runtime.components import Atmosphere, Camera, ScriptBinding
from loreengine.sdk.source import read_source

from .room import is_room_scene, make_dispatch, make_room


SCENES = {"room": make_room, "dispatch": make_dispatch}


def dispatch_id(project):
    return uuid5(project.project_id, "loreengine:dispatch")


def migrate_legacy_rooms(project, story):
    chapters = story.get("chapters") if isinstance(story, dict) else None
    if (project.has_scene_catalog or not is_room_scene(project.scene) or not isinstance(chapters, dict)
            or not any(isinstance(chapter, dict) and chapter.get("scene") == "dispatch"
                       for chapter in chapters.values())):
        return
    primary = project.scenes[project.scene_id]
    project.scenes[project.scene_id] = replace(primary, name="Maintenance")
    dispatch = make_dispatch()
    atmosphere = next((part for entity in primary.scene.entities() for part in primary.scene.components(entity.id)
                       if isinstance(part, Atmosphere)), None)
    if atmosphere is not None:
        dispatch.add_component(dispatch.create("Dispatch air").id, atmosphere)
    project.add_scene("Dispatch", dispatch, scene_id=dispatch_id(project))
    nodes = story.get("nodes")
    start = story.get("start")
    node = nodes.get(start) if isinstance(nodes, dict) and isinstance(start, str) else None
    chapter = node.get("chapter") if isinstance(node, dict) else None
    if isinstance(chapter, str) and isinstance(chapters.get(chapter), dict):
        if chapters[chapter].get("scene") == "dispatch":
            project.startup_scene_id = dispatch_id(project)


def story_scenes(project):
    scenes = {str(item.id): item for item in project.scenes.values()}
    if is_room_scene(project.scene):
        scenes["room"] = project.scenes[project.scene_id]
    if dispatch_id(project) in project.scenes:
        scenes["dispatch"] = project.scenes[dispatch_id(project)]
    return scenes


def validate_camera(scene, label):
    if sum(isinstance(part, Camera) for entity in scene.entities() for part in scene.components(entity.id)) != 1:
        raise ValueError(f"{label} needs exactly one camera")


def project_graph(project, data):
    authored = project.has_scene_catalog
    migrate_legacy_rooms(project, data)
    scenes = story_scenes(project)
    graph = Graph(data, scenes)
    for chapter in graph.chapters.values():
        target = scenes[chapter["scene"]]
        validate_camera(target.scene, f"Scene {target.name}")
    opening = scenes[graph.chapters[graph.nodes[graph.start]["chapter"]]["scene"]]
    if authored and opening.id != project.startup_scene_id:
        raise ValueError(f"Story opens in {opening.name}. Set it as Startup Scene or change the story start node.")
    return graph


def playback_scenes(project, startup, graph=None):
    if startup == "scene":
        return (project.startup_scene,)
    if startup == "room":
        return (project.scene,)
    registry = story_scenes(project)
    return tuple(dict.fromkeys(registry[chapter["scene"]].scene for chapter in graph.chapters.values()))


def approved_room_sources(project, approvals, *, scenes=None):
    sources = {}
    for scene in (project.scene,) if scenes is None else scenes:
        for entity in scene.entities():
            for item in scene.components(entity.id):
                if isinstance(item, ScriptBinding) and item.path not in sources:
                    source = read_source(project, item.path)
                    if approvals.get(item.path) != source.digest:
                        raise ValueError(f"source was not approved: {item.path}")
                    sources[item.path] = source
    return sources
