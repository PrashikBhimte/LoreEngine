"""Translate authoring data into an isolated Panda3D viewport scene."""

from uuid import uuid4

from panda3d.core import (
    BitMask32, CollisionBox, CollisionHandlerQueue, CollisionNode, CollisionRay,
    CollisionTraverser, Point3,
)

from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import BoxBody, BoxMesh, Camera, ModelAsset, ScriptBinding, StaticCollision, TriggerBox
from loreengine.runtime.scene import Scene, Transform


VIEWPORT_SIZE = (800, 600)
PICK_MASK = BitMask32.bit(5)


def preview_scene(source: Scene, playing: bool) -> tuple[Scene, object]:
    scene = Scene()
    attachment = {}
    for entity in source.entities():
        parent = attachment.get(entity.parent, entity.parent)
        scene.create(entity.name, entity_id=entity.id, parent=parent)
        pose = source.component(entity.id, Transform)
        components = source.components(entity.id)
        body = next((item for item in components if isinstance(item, BoxBody)), None)
        # Bullet root transforms stay rigid. Put authored scale on a visual
        # child and bake the same scale into collision dimensions.
        visual_id = entity.id
        if playing and body is not None and pose.scale != (1, 1, 1):
            scene.set_transform(entity.id, Transform(pose.position, pose.rotation))
            scene.add_component(
                entity.id, BoxBody(tuple(length * abs(scale) for length, scale in zip(body.size, pose.scale)), body.mass),
            )
            visual = scene.create(entity.name + " geometry", parent=entity.id)
            visual_id = visual.id
            scene.set_transform(visual_id, Transform(scale=pose.scale))
            attachment[entity.id] = visual_id
        else:
            scene.set_transform(entity.id, pose)
            if playing and body is not None:
                scene.add_component(entity.id, body)
        for component in components:
            if isinstance(component, ScriptBinding):
                continue
            if isinstance(component, (StaticCollision, TriggerBox)) and not playing:
                continue
            if not isinstance(component, (Transform, BoxBody, Camera)):
                scene.add_component(visual_id, component)
    camera_id = uuid4()
    camera = scene.create("Editor view", entity_id=camera_id)
    scene.add_component(camera.id, Camera())
    return scene, camera.id


class Preview:
    def __init__(self, source: Scene, playing: bool, project=None, report_warning=None):
        scene, camera_id = preview_scene(source, playing)
        self.runtime = Runtime(scene, window=False, sync_video=False, offscreen_size=VIEWPORT_SIZE,
                               project=project, report_warning=report_warning)
        try:
            self.camera = self.runtime.entity_node(camera_id)
            self.lens = self.runtime.view_camera.node().getLens()
            self.ray = CollisionRay()
            pick = CollisionNode("editor pick ray")
            pick.addSolid(self.ray)
            pick.setFromCollideMask(PICK_MASK)
            pick.setIntoCollideMask(BitMask32.allOff())
            self.queue = CollisionHandlerQueue()
            self.traverser = CollisionTraverser()
            self.traverser.addCollider(self.runtime.view_camera.attachNewNode(pick), self.queue)
            if not playing:
                for entity in source.entities():
                    for component in source.components(entity.id):
                        if isinstance(component, BoxMesh):
                            self._add_pick_box(entity.id, Point3(0), [length / 2 for length in component.size])
                        elif isinstance(component, ModelAsset):
                            node = self.runtime.entity_node(entity.id)
                            bounds = node.getTightBounds(node)
                            if bounds is not None:
                                low, high = bounds
                                self._add_pick_box(entity.id, (high + low) / 2,
                                                   [max(0.02, extent / 2) for extent in high - low])
        except BaseException:
            self.runtime.close()
            raise

    def _add_pick_box(self, entity_id, center, half_size):
        node = CollisionNode("editor pick box")
        node.addSolid(CollisionBox(center, *half_size))
        node.setFromCollideMask(BitMask32.allOff())
        node.setIntoCollideMask(PICK_MASK)
        path = self.runtime.entity_node(entity_id).attachNewNode(node)
        path.setPythonTag("entity", entity_id)

    def pick(self, x, y):
        self.ray.setFromLens(self.runtime.view_camera.node(), x, y)
        self.queue.clearEntries()
        self.traverser.traverse(self.camera.getParent())
        if self.queue.getNumEntries():
            self.queue.sortEntries()
            return self.queue.getEntry(0).getIntoNodePath().getPythonTag("entity")
        return None

    def close(self):
        self.traverser.clearColliders()
        self.runtime.close()
