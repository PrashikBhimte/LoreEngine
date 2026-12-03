"""Repeated props reuse geometry while retaining independent scene state."""

from panda3d.core import Vec3

from loreengine.editor.preview import preview_scene
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import BoxMesh, StaticCollision
from loreengine.runtime.scene import Scene, Transform


def test_repeated_boxes_share_vertex_data_and_keep_independent_state():
    scene = Scene()
    red = scene.create("Red prop")
    blue = scene.create("Blue prop")
    scene.add_component(red.id, BoxMesh((1, 1, 1), (1, 0, 0, 1)))
    scene.add_component(blue.id, BoxMesh((1, 1, 1), (0, 0, 1, 1)))
    scene.set_transform(blue.id, Transform((2, 0, 0)))
    with Runtime(scene, window=False) as runtime:
        left = runtime.entity_node(red.id).find("**/+GeomNode")
        right = runtime.entity_node(blue.id).find("**/+GeomNode")
        assert left.node() != right.node()
        assert left.node().getGeom(0).getVertexData() == right.node().getGeom(0).getVertexData()
        assert tuple(left.getColor()) == (1, 0, 0, 1)
        assert tuple(right.getColor()) == (0, 0, 1, 1)
        assert right.getPos(runtime.scene_root) == Vec3(2, 0, 0)
        runtime.clear_scene()
        assert not runtime._box_meshes


def test_collision_proxy_is_editable_in_preview_and_active_in_play():
    scene = Scene()
    prop = scene.create("Collision prop")
    proxy = StaticCollision((1, 1, 1))
    scene.add_component(prop.id, BoxMesh((1, 1, 1), (1, 0, 0, 1)))
    scene.add_component(prop.id, proxy)
    editing, _ = preview_scene(scene, playing=False)
    with Runtime(editing, window=False) as runtime:
        runtime.set_preview_transform(prop.id, Transform((2, 0, 0)))
        assert runtime.position(prop.id) == (2, 0, 0)
    playing, _ = preview_scene(scene, playing=True)
    with Runtime(playing, window=False) as runtime:
        assert runtime.world.getNumRigidBodies() == 1
