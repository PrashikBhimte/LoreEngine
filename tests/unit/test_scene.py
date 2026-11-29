from dataclasses import dataclass
from uuid import UUID

import pytest

from loreengine.runtime.scene import Scene, Transform


def test_transforms_use_finite_local_vectors_and_unit_xyzw_quaternions():
    pose = Transform(position=[1, 2, 3], rotation=(0, 0, 1e308, 1e308))
    assert pose.position == (1.0, 2.0, 3.0)
    assert pose.rotation == pytest.approx((0, 0, 2**-0.5, 2**-0.5))
    assert pose.scale == (1, 1, 1)


@pytest.mark.parametrize(
    "kwargs",
    [{"position": (1, 2)}, {"scale": (1, float("inf"), 1)}, {"rotation": (0, 0, 0, 0)}],
)
def test_rejects_invalid_transform(kwargs):
    with pytest.raises(ValueError):
        Transform(**kwargs)


@dataclass(frozen=True)
class Marker:
    label: str


def test_stable_ids_components_and_cleanup():
    scene = Scene()
    saved_id = UUID(int=1)
    root = scene.create("root", entity_id=saved_id)
    child = scene.create("child", parent=root.id)
    assert scene.get(saved_id) == root
    assert child.id != root.id and child.parent == saved_id
    assert scene.entities() == (root, child)
    with pytest.raises(ValueError, match="Duplicate entity ID"):
        scene.create("duplicate", entity_id=saved_id)
    with pytest.raises(KeyError):
        scene.create("orphan", parent=UUID(int=2))

    transform = Transform(position=(0, 0, 5))
    scene.set_transform(child.id, transform)
    assert scene.component(child.id, Transform) is transform
    marker = Marker("sample")
    scene.add_component(child.id, marker)
    assert scene.component(child.id, Marker) is marker
    with pytest.raises(ValueError, match="already has Marker"):
        scene.add_component(child.id, Marker("duplicate"))
    with pytest.raises(ValueError, match="Remove children"):
        scene.remove(root.id)
    scene.remove(child.id)
    with pytest.raises(KeyError):
        scene.component(child.id, Marker)
    scene.clear()
    assert scene.entities() == ()
