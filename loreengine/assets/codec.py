"""Version 1 scene and component serialization."""

from dataclasses import asdict
from uuid import UUID

from loreengine.runtime.components import (
    AmbientLight, BoxBody, BoxMesh, Camera, DirectionalLight, LodModels, MaterialOverride, ModelAsset, PointLight,
    ReflectionProbe, StaticCollision,
    Atmosphere, ScriptBinding, TriggerBox,
)
from loreengine.runtime.scene import Scene, Transform


COMPONENT_TYPES = {
    "box_mesh": BoxMesh, "box_body": BoxBody, "camera": Camera,
    "ambient_light": AmbientLight, "directional_light": DirectionalLight, "point_light": PointLight,
    "model": ModelAsset, "lod_models": LodModels, "material": MaterialOverride,
    "script": ScriptBinding, "trigger_box": TriggerBox,
    "atmosphere": Atmosphere,
    "reflection_probe": ReflectionProbe,
    "static_collision": StaticCollision,
}
COMPONENT_NAMES = {kind: name for name, kind in COMPONENT_TYPES.items()}


def encode_scene(scene: Scene, scene_id: UUID) -> dict:
    entities = []
    for entity in scene.entities():
        transform = asdict(scene.component(entity.id, Transform))
        components = {
            COMPONENT_NAMES[type(component)]: asdict(component)
            for component in scene.components(entity.id) if type(component) is not Transform
        }
        entities.append({
            "id": str(entity.id), "name": entity.name, "parent": str(entity.parent) if entity.parent else None,
            "transform": transform, "components": components,
        })
    return {"schema_version": 1, "scene_id": str(scene_id), "entities": entities}


def decode_scene(document: dict) -> tuple[UUID, Scene]:
    if not isinstance(document, dict) or type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise ValueError("unsupported scene schema version")
    scene_id = UUID(document["scene_id"])
    records = {}
    for entry in document["entities"]:
        entity_id = UUID(entry["id"])
        if entity_id in records:
            raise ValueError(f"duplicate entity ID: {entity_id}")
        records[entity_id] = entry
    scene = Scene()
    visiting = set()

    def load(entity_id):
        if entity_id in visiting:
            raise ValueError(f"parent cycle at {entity_id}")
        try:
            scene.get(entity_id)
            return
        except KeyError:
            pass
        if entity_id not in records:
            raise ValueError(f"unknown parent entity: {entity_id}")
        entry = records[entity_id]
        visiting.add(entity_id)
        parent = UUID(entry["parent"]) if entry["parent"] is not None else None
        if parent is not None:
            load(parent)
        if not isinstance(entry["name"], str):
            raise ValueError("entity name must be text")
        scene.create(entry["name"], entity_id=entity_id, parent=parent)
        scene.set_transform(entity_id, Transform(**entry["transform"]))
        for name, fields in entry["components"].items():
            if name not in COMPONENT_TYPES:
                raise ValueError(f"unsupported component: {name}")
            fields = dict(fields)
            if name == "model":
                fields["asset_id"] = UUID(fields["asset_id"])
            elif name == "lod_models":
                fields["asset_ids"] = tuple(UUID(value) for value in fields["asset_ids"])
            if name == "material" and fields.get("texture_id") is not None:
                fields["texture_id"] = UUID(fields["texture_id"])
            scene.add_component(entity_id, COMPONENT_TYPES[name](**fields))
        visiting.remove(entity_id)

    for entity_id in records:
        load(entity_id)
    return scene_id, scene
