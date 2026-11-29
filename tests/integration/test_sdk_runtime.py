from pathlib import Path
import sys

import pytest

from loreengine.assets.project import Project
from loreengine.runtime.backend import FIXED_STEP, Runtime
from loreengine.runtime.components import ScriptBinding, TriggerBox
from loreengine.runtime.demo import CUBE_ID, make_demo_scene
from loreengine.runtime.scene import Transform
from loreengine.sdk.source import read_source


ROTATION_EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "rotate.py"
SCRIPT = "scripts/test.py"


def project_source(tmp_path, scene, text):
    project = Project.create(tmp_path / "project", scene)
    path = project.resolve(SCRIPT)
    path.parent.mkdir()
    path.write_text(text, encoding="utf-8")
    return project, path


def test_timer_event_lifecycle_unsubscribe_and_stop(tmp_path):
    scene = make_demo_scene()
    scene.add_component(CUBE_ID, ScriptBinding(SCRIPT, (("speed", 60),)))
    project, _ = project_source(tmp_path, scene, '''
from loreengine.sdk import Behaviour, exposed

class Script(Behaviour):
    speed = exposed(30.0, minimum=0, maximum=120)

    def on_start(self, context):
        self.context = context
        self.calls = ["start"]
        assert context.find("Falling cube") == context.entity
        assert context.get(context.entity.id).name == "Falling cube"
        assert context.find("unknown") is None
        cancel = context.subscribe("ignored", lambda value: self.calls.append("unexpected event"))
        cancel()
        self.unsubscribe = context.subscribe("move", self.event)
        context.emit("ignored")
        context.emit("move", "first")
        context.emit("move", "second")
        cancel = context.after(0, lambda: self.calls.append("unexpected timer"))
        cancel()
        context.after(1 / 120, lambda: self.calls.append("timer"))

    def event(self, value):
        self.calls.append(value)
        self.unsubscribe()

    def on_update(self, seconds):
        self.calls.append("update")
        self.context.entity.rotate(heading=self.speed * seconds)

    def on_stop(self):
        self.calls.append("stop")
''')
    reports = []
    with Runtime(scene, window=False, project=project, report_warning=reports.append) as runtime:
        source = read_source(project, SCRIPT)
        runtime.enable_scripts(scene, {SCRIPT: source})
        behaviour = runtime._scripts.instances[CUBE_ID].script
        module_name = type(behaviour).__module__
        assert behaviour.calls == ["start"]
        runtime.advance(FIXED_STEP)
        assert behaviour.calls == ["start", "first", "timer", "update"]
        assert runtime.entity_node(CUBE_ID).getH() == pytest.approx(0.5, abs=0.02)
    assert behaviour.calls[-1] == "stop"
    assert module_name not in sys.modules
    with pytest.raises(RuntimeError, match="closed"):
        behaviour.context.entity.rotate()
    assert reports == []


def test_native_collision_trigger_and_sdk_services(tmp_path):
    scene = make_demo_scene()
    trigger = scene.create("Sensor")
    scene.set_transform(trigger.id, Transform(position=(0, 0, 3.2)))
    scene.add_component(trigger.id, TriggerBox((4, 4, 0.7)))
    scene.add_component(CUBE_ID, ScriptBinding(SCRIPT))
    project, _ = project_source(tmp_path, scene, '''
from loreengine.sdk import Behaviour

class Script(Behaviour):
    def on_start(self, context):
        self.context = context
        self.contacts = []
        self.context.find("Point light").set_light_color((0.2, 0.4, 0.6, 1))
        self.context.entity.apply_impulse((0.2, 0, 0))

    def on_update(self, seconds):
        self.action = self.context.action("forward")

    def on_trigger_enter(self, contact):
        self.contacts.append(("trigger enter", contact.other.name))

    def on_trigger_exit(self, contact):
        self.contacts.append(("trigger exit", contact.other.name))

    def on_collision_enter(self, contact):
        self.contacts.append(("collision enter", contact.other.name))

    def on_collision_exit(self, contact):
        self.contacts.append(("collision exit", contact.other.name))
''')
    reports = []
    with Runtime(scene, window=False, project=project, report_warning=reports.append) as runtime:
        runtime.enable_scripts(scene, {SCRIPT: read_source(project, SCRIPT)})
        instance = runtime._scripts.instances[CUBE_ID].script
        entity = instance.context.entity
        assert entity.velocity[0] == pytest.approx(0.1)
        body_light = runtime._entity_lights[instance.context.find("Point light").id][0]
        assert tuple(body_light.getColor()) == pytest.approx((0.2, 0.4, 0.6, 1))
        runtime.input.press("w")
        for _ in range(260):
            runtime.advance(FIXED_STEP)
        assert instance.action
        assert ("trigger enter", "Sensor") in instance.contacts
        assert ("trigger exit", "Sensor") in instance.contacts
        assert ("collision enter", "Ground") in instance.contacts
        entity.set_transform(Transform(position=(0, 0, 5)))
        assert entity.transform.position == pytest.approx((0, 0, 5))
        runtime.advance(FIXED_STEP)
        assert ("collision exit", "Ground") in instance.contacts
    assert runtime.world.getNumGhosts() == 0
    assert reports == []


def test_runtime_errors_isolate_behaviour_and_source_reloads(tmp_path):
    scene = make_demo_scene()
    scene.add_component(CUBE_ID, ScriptBinding(SCRIPT))
    other = scene.create("Healthy")
    scene.add_component(other.id, ScriptBinding(SCRIPT))
    project, path = project_source(tmp_path, scene, '''
from loreengine.sdk import Behaviour

class Script(Behaviour):
    def on_start(self, context):
        self.context = context
        self.calls = []
        context.subscribe("hello", self.calls.append)

    def on_update(self, seconds):
        if self.context.entity.name == "Falling cube":
            raise RuntimeError("example update failure")
        self.context.emit("hello", "healthy")

    def on_stop(self):
        self.calls.append("stopped")
''')
    reports = []
    with Runtime(scene, window=False, report_warning=reports.append) as runtime:
        first = read_source(project, SCRIPT)
        runtime.enable_scripts(scene, {SCRIPT: first})
        failed = runtime._scripts.instances[CUBE_ID].script
        healthy = runtime._scripts.instances[other.id].script
        for _ in range(4):
            runtime.advance(FIXED_STEP)
        assert failed.calls == ["stopped"]
        assert healthy.calls == ["healthy"] * 3
        assert len(reports) == 1 and "example update failure" in reports[0]
        assert "scripts/test.py" in reports[0] and str(CUBE_ID) in reports[0]

    path.write_text(ROTATION_EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    with Runtime(scene, window=False) as runtime:
        corrected = read_source(project, SCRIPT)
        assert corrected.digest != first.digest
        runtime.enable_scripts(scene, {SCRIPT: corrected})
        runtime.advance(FIXED_STEP)
        assert runtime.entity_node(other.id).getH() == pytest.approx(0.375)
