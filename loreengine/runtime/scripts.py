"""Session-owned execution of explicitly approved, compiled behaviour source."""

from dataclasses import dataclass
from itertools import count
from math import isfinite
import sys
import traceback
from types import ModuleType
from uuid import uuid4
from panda3d.core import TextNode

from loreengine.sdk import Behaviour, Contact, Context
from loreengine.sdk.api import Exposed

from .components import ScriptBinding


@dataclass
class _Instance:
    script: Behaviour
    context: Context
    label: str
    enabled: bool = True


class ScriptSession:
    def __init__(self, runtime, report):
        self.runtime = runtime
        self.report = report
        self.instances = {}
        self._modules = {}
        self._listeners = {}
        self._timers = {}
        self._events = []
        self._numbers = count()
        self._time = 0.0
        self._closed = False
        self._failed_sources = set()
        self._ui_actions = {}
        self._world_labels = []

    def require_open(self):
        if self._closed:
            raise RuntimeError("script session is closed")

    def start(self, scene, sources):
        for entity in scene.entities():
            for binding in scene.components(entity.id):
                if isinstance(binding, ScriptBinding):
                    label = f"{binding.path} [{entity.name}, {entity.id}]"
                    if binding.path in self._failed_sources:
                        continue
                    try:
                        source = sources[binding.path]
                        script = self._script_class(source)()
                        for name, value in binding.overrides:
                            if not isinstance(getattr(type(script), name, None), Exposed):
                                raise ValueError(f"unknown exposed property: {name}")
                            setattr(script, name, value)
                        entry = _Instance(script, Context(self, entity.id, self.runtime, entity.id), label)
                        self.instances[entity.id] = entry
                    except (Exception, SystemExit) as exc:
                        self._report(label, "load", exc)
        for entity_id, entry in self.instances.items():
            self._call(entity_id, "on_start", entry.script.on_start, entry.context)

    def _script_class(self, source):
        if source.relative not in self._modules:
            module = ModuleType(f"_loreengine_play_{uuid4().hex}")
            module.__file__ = str(source.path)
            sys.modules[module.__name__] = module
            try:
                exec(source.code, module.__dict__)
                script = module.__dict__.get("Script")
                if not isinstance(script, type) or script is Behaviour or not issubclass(script, Behaviour):
                    raise TypeError("script must declare class Script(Behaviour)")
                self._modules[source.relative] = module
            except (Exception, SystemExit):
                self._failed_sources.add(source.relative)
                sys.modules.pop(module.__name__, None)
                raise
        return self._modules[source.relative].Script

    def _report(self, label, phase, exc):
        details = "".join(traceback.format_exception(exc)).rstrip()
        self.report(f"{label} {phase}:\n{details}")

    def _call(self, owner, phase, callback, *args):
        entry = self.instances.get(owner)
        if entry is None or not entry.enabled:
            return
        try:
            callback(*args)
        except (Exception, SystemExit) as exc:
            entry.enabled = False
            self._release(owner)
            self._report(entry.label, phase, exc)
            if phase != "on_stop":
                try:
                    entry.script.on_stop()
                except (Exception, SystemExit) as stop_error:
                    self._report(entry.label, "on_stop", stop_error)
                finally:
                    self._release(owner)

    def _release(self, owner):
        for table in (self._listeners, self._timers):
            for key in [key for key, data in table.items() if data[0] == owner]:
                table.pop(key, None)
        for key in [key for key, data in self._ui_actions.items() if data[0] == owner]:
            self._ui_actions.pop(key, None)
        for key, node in tuple(self._world_labels):
            if key == owner:
                node.removeNode()
                self._world_labels.remove((key, node))

    def emit(self, name, payload):
        self.require_open()
        self._events.append((name, payload))

    def subscribe(self, owner, name, callback):
        self.require_open()
        token = next(self._numbers)
        self._listeners[token] = (owner, name, callback)
        return lambda: self._listeners.pop(token, None)

    def after(self, owner, seconds, callback):
        self.require_open()
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("timer delay must be finite and nonnegative")
        token = next(self._numbers)
        self._timers[token] = (owner, self._time + seconds, callback)
        return lambda: self._timers.pop(token, None)

    def step(self, seconds):
        self._time += seconds
        events, self._events = self._events, []
        due = sorted((time, token) for token, (_, time, _) in self._timers.items()
                     if time <= self._time + 1e-12)
        for name, payload in events:
            for token, (owner, subscribed, callback) in tuple(self._listeners.items()):
                if token in self._listeners and subscribed == name:
                    self._call(owner, f"event {name}", callback, payload)
        for _, token in due:
            timer = self._timers.pop(token, None)
            if timer is not None:
                owner, _, callback = timer
                self._call(owner, "timer", callback)
        for owner, entry in self.instances.items():
            self._call(owner, "on_update", entry.script.on_update, seconds)

    def contact(self, phase, owner, other):
        entry = self.instances.get(owner)
        if entry is not None and entry.enabled:
            self._call(owner, phase, getattr(entry.script, phase), Contact(entry.context.get(other)))

    def interact(self, owner):
        entry = self.instances.get(owner)
        if entry is not None and entry.enabled:
            self._call(owner, "on_interact", entry.script.on_interact, entry.context)

    def register_ui(self, owner, action, callback):
        self.require_open()
        self._ui_actions[action] = owner, callback

    def invoke_ui(self, action):
        entry = self._ui_actions.get(action)
        if entry is not None:
            owner, callback = entry
            self._call(owner, f"UI action {action}", callback)

    def world_label(self, owner, text, position, scale):
        self.require_open()
        label = TextNode("script world label")
        label.setText(text)
        label.setAlign(TextNode.ACenter)
        label.setTextColor(0.97, 0.78, 0.43, 1)
        node = self.runtime.scene_root.attachNewNode(label)
        node.setPos(*position)
        node.setScale(scale)
        self._world_labels.append((owner, node))
        return node

    def close(self):
        if self._closed:
            return
        for owner, entry in reversed(tuple(self.instances.items())):
            self._call(owner, "on_stop", entry.script.on_stop)
        self._closed = True
        self._listeners.clear()
        self._timers.clear()
        self._events.clear()
        self._ui_actions.clear()
        for _, node in self._world_labels:
            node.removeNode()
        self._world_labels.clear()
        self.instances.clear()
        for module in self._modules.values():
            sys.modules.pop(module.__name__, None)
        self._modules.clear()
