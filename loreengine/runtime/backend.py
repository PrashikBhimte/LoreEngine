"""Panda3D graphics and Bullet simulation for one instantiated scene."""

import logging
from math import isfinite

from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBase import ShowBase
from panda3d.bullet import BulletBoxShape, BulletRigidBodyNode, BulletWorld
from panda3d.core import (
    AmbientLight as PandaAmbientLight,
    ClockObject,
    DirectionalLight as PandaDirectionalLight,
    Filename,
    GraphicsBuffer,
    GraphicsOutput,
    NodePath,
    PointLight as PandaPointLight,
    Quat,
    Texture,
    Vec3,
    WindowProperties,
    loadPrcFileData,
    unloadPrcFile,
)

from .components import (
    AmbientLight, BoxBody, BoxMesh, Camera, DirectionalLight, MaterialOverride, ModelAsset, PointLight,
)
from .geometry import box_geometry
from .input import InputState
from .scene import Scene, Transform


LOG = logging.getLogger(__name__)
FIXED_STEP = 1 / 120
MAX_FRAME_TIME = 0.1
LIGHTS = {
    AmbientLight: PandaAmbientLight,
    DirectionalLight: PandaDirectionalLight,
    PointLight: PandaPointLight,
}
CAMERA_KEYS = {
    "w": "forward", "s": "backward", "a": "left", "d": "right",
    "e": "up", "q": "down", "arrow_left": "turn_left", "arrow_right": "turn_right",
    "arrow_up": "look_up", "arrow_down": "look_down",
}


class _Application(ShowBase):
    def finalizeExit(self):
        self.taskMgr.stop()


class Runtime:
    """Own native resources for a snapshot of a scene. Use as a context manager."""

    def __init__(self, scene: Scene, *, window: bool = True, sync_video: bool = True,
                 offscreen_size: tuple[int, int] | None = None, project=None, report_warning=None):
        self._base = None
        self._readback = None
        self._events = DirectObject()
        self._config = loadPrcFileData(
            "LoreEngine runtime",
            f"audio-library-name null\nsync-video {'true' if sync_video else 'false'}",
        )
        self._nodes = {}
        self._project = project
        self._warn = report_warning or LOG.warning
        self._bodies = []
        self._camera = None
        self._accumulator = 0.0
        self.input = InputState(CAMERA_KEYS)
        self.world = BulletWorld()
        self.world.setGravity(Vec3(0, 0, -9.81))
        try:
            self._base = _Application(windowType="none")
            self._root = self._base.render.attachNewNode("LoreEngine scene")
            if window or offscreen_size is not None:
                props = WindowProperties()
                props.setTitle("LoreEngine | Stage 01 — Core Runtime")
                props.setSize(*(offscreen_size or (1024, 720)))
                output_type = "offscreen" if offscreen_size is not None else "onscreen"
                if not self._base.openDefaultWindow(props=props, type=output_type):
                    raise RuntimeError("Panda3D could not open the runtime window")
                if offscreen_size is not None and not isinstance(self.window, GraphicsBuffer):
                    raise RuntimeError("Panda3D did not create an offscreen buffer")
                if offscreen_size is not None:
                    self._readback = Texture("viewport readback")
                    self.window.addRenderTexture(self._readback, GraphicsOutput.RTMCopyRam, GraphicsOutput.RTPColor)
                self._base.disableMouse()
                self._base.setBackgroundColor(0.075, 0.11, 0.18)
            for entity in scene.entities():
                self._instantiate(entity, scene)
            if self.window is not None and self._camera is None:
                raise ValueError("a graphical scene needs a Camera component")
            for key in CAMERA_KEYS:
                self._events.accept(key, self.input.press, [key])
                self._events.accept(key + "-up", self.input.release, [key])
            self._events.accept("escape", self._base.taskMgr.stop)
            self._events.accept("window-event", self._window_event)
            self._base.taskMgr.add(self._tick, "LoreEngine runtime")
            LOG.info("Started runtime with %d entities and %d rigid bodies", len(self._nodes), len(self._bodies))
        except BaseException:
            self.close()
            raise

    def _instantiate(self, entity, scene):
        transform = scene.component(entity.id, Transform)
        components = scene.components(entity.id)
        body = next((component for component in components if isinstance(component, BoxBody)), None)
        parent = self._root if entity.parent is None else self._nodes[entity.parent]
        if body is None:
            node = parent.attachNewNode(entity.name)
        else:
            if entity.parent is not None or transform.scale != (1, 1, 1):
                raise ValueError("box bodies require root entities with unit scale")
            rigid = BulletRigidBodyNode(entity.name)
            rigid.addShape(BulletBoxShape(Vec3(*body.size) * 0.5))
            rigid.setMass(body.mass)
            node = parent.attachNewNode(rigid)
        self._apply_pose(node, transform)
        self._nodes[entity.id] = node
        if body is not None:
            self.world.attachRigidBody(rigid)
            self._bodies.append(rigid)
        for component in components:
            if isinstance(component, BoxMesh):
                mesh = node.attachNewNode(box_geometry(component.size))
                mesh.setColor(*component.color)
            elif isinstance(component, Camera):
                if self._camera is not None:
                    raise ValueError("Stage 01 supports one active camera")
                self._camera = node
                if self._base.win is not None:
                    self._base.camera.reparentTo(node)
                    self._base.camLens.setFov(component.fov)
            elif type(component) in LIGHTS:
                light = LIGHTS[type(component)](entity.name)
                light.setColor(component.color)
                path = node.attachNewNode(light)
                self._root.setLight(path)
            elif isinstance(component, ModelAsset):
                self._load_model(node, entity.name, component)
        material = next((item for item in components if isinstance(item, MaterialOverride)), None)
        if material is not None:
            self._apply_material(node, entity.name, material)

    def _load_model(self, node, name, component):
        from gltf import load_model

        from loreengine.assets.formats import model_dependencies

        if self._project is None:
            self._warn(f"{name}: model requires a project")
            return
        try:
            path = self._project.path(component.asset_id, "model")
            model_dependencies(path)
            node.attachNewNode(load_model(str(path)))
        except (OSError, RuntimeError, ValueError, KeyError, TypeError, IndexError) as exc:
            self._warn(f"{name}: {exc}")

    def _apply_material(self, node, name, material):
        if material.tint is not None:
            node.setColorScale(*material.tint)
        if material.texture_id is not None and self._project is not None:
            try:
                path = self._project.path(material.texture_id, "texture")
                texture = self._base.loader.loadTexture(Filename.fromOsSpecific(str(path)))
                node.setTexture(texture, 10)
            except (OSError, RuntimeError, ValueError) as exc:
                self._warn(f"{name}: {exc}")

    @property
    def window(self):
        return self._base.win if self._base is not None else None

    @property
    def view_camera(self):
        return self._base.cam

    @staticmethod
    def _apply_pose(node, transform):
        node.setPos(*transform.position)
        x, y, z, w = transform.rotation
        node.setQuat(Quat(w, x, y, z))
        node.setScale(*transform.scale)

    def entity_node(self, entity_id) -> NodePath:
        return self._nodes[entity_id]

    def set_preview_transform(self, entity_id, transform: Transform) -> None:
        node = self.entity_node(entity_id)
        if isinstance(node.node(), BulletRigidBodyNode):
            raise ValueError("preview transforms cannot edit a physics body")
        self._apply_pose(node, transform)

    def render_texture(self):
        if self._readback is None:
            raise RuntimeError("render requires an offscreen readback buffer")
        self._base.graphicsEngine.renderFrame()
        return self._readback

    def position(self, entity_id) -> tuple[float, float, float]:
        return tuple(self._nodes[entity_id].getPos(self._root))

    def _window_event(self, window):
        if window == self.window and not window.getProperties().getForeground():
            self.input.clear()

    def advance(self, seconds: float) -> None:
        if self._base is None:
            raise RuntimeError("runtime is closed")
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("elapsed time must be finite and nonnegative")
        elapsed = min(seconds, MAX_FRAME_TIME)
        self._accumulator += elapsed
        while self._accumulator >= FIXED_STEP:
            self.world.doPhysics(FIXED_STEP, 0)
            self._accumulator -= FIXED_STEP
        if self._camera is not None:
            self._move_camera(elapsed)

    def _move_camera(self, elapsed: float):
        camera = self._camera
        axis = self.input.axis
        offset = Vec3(axis("right", "left"), axis("forward", "backward"), axis("up", "down"))
        if offset.normalize():
            camera.setPos(camera, offset * (5 * elapsed))
        heading = axis("turn_left", "turn_right") * 90 * elapsed
        pitch = axis("look_up", "look_down") * 75 * elapsed
        if heading:
            camera.setH(camera.getH() + heading)
        if pitch:
            camera.setP(max(-85, min(85, camera.getP() + pitch)))

    def _tick(self, task):
        self.advance(ClockObject.getGlobalClock().getDt())
        return task.cont

    def run(self) -> None:
        if self.window is None:
            raise RuntimeError("run requires an open graphical window")
        self._base.run()

    def close(self) -> None:
        self._events.ignoreAll()
        self.input.clear()
        for body in self._bodies:
            self.world.removeRigidBody(body)
        self._bodies.clear()
        if self._base is not None:
            self._base.taskMgr.remove("LoreEngine runtime")
            self._root.clearLight()
            if self._readback is not None:
                self.window.clearRenderTextures()
                self._readback = None
            self._base.destroy()
            self._root.removeNode()
            self._nodes.clear()
            self._camera = None
            self._base = None
            LOG.info("Stopped runtime")
        if self._config is not None:
            unloadPrcFile(self._config)
            self._config = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
