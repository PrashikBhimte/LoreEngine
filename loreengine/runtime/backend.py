"""Own Panda3D graphics and the active Bullet scene."""

import logging
from math import isfinite
import sys

from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBase import ShowBase
from panda3d.bullet import BulletBoxShape, BulletDebugNode, BulletGhostNode, BulletRigidBodyNode, BulletWorld
from panda3d.core import (
    AmbientLight as PandaAmbientLight,
    ClockObject,
    DirectionalLight as PandaDirectionalLight,
    Filename,
    Fog,
    GraphicsBuffer,
    GraphicsOutput,
    LODNode,
    NodePath,
    PointLight as PandaPointLight,
    Quat,
    Texture,
    TransformState,
    Vec3,
    WindowProperties,
    loadPrcFileData,
    unloadPrcFile,
)

from .audio import AudioMixer
from .components import (
    AmbientLight, Atmosphere, BoxBody, BoxMesh, Camera, DirectionalLight, LodModels, MaterialOverride, ModelAsset, PointLight,
    ReflectionProbe, StaticCollision,
    TriggerBox,
)
from .geometry import box_geometry
from .input import InputState
from .scene import Scene, Transform, _finite_vector
from .scripts import ScriptSession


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

    def __init__(self, scene: Scene | None, *, window: bool = True, sync_video: bool = True,
                 offscreen_size: tuple[int, int] | None = None, project=None, report_warning=None,
                 camera_controls: bool = True, window_size: tuple[int, int] | None = None,
                 window_title: str = "LoreEngine | Stage 01 — Core Runtime", fullscreen: bool | None = None):
        self._base = None
        self._readback = None
        self._events = DirectObject()
        self._config = loadPrcFileData(
            "LoreEngine runtime",
            f"audio-library-name null\nsync-video {'true' if sync_video else 'false'}",
        )
        self._nodes = {}
        self._box_meshes = {}
        self._names = {}
        self._ids_by_body = {}
        self._entity_lights = {}
        self._ghosts = {}
        self._contacts = set()
        self._overlaps = set()
        self._scripts = None
        self._audio = AudioMixer()
        self._project = project
        self._strict_assets = False
        self._warn = report_warning or LOG.warning
        self._bodies = []
        self._camera = None
        self._accumulator = 0.0
        self.simulation_ticks = 0
        self._frame_driver = None
        self._pbr = None
        self._shadow_quality = "off"
        self._camera_controls = camera_controls
        self.input = InputState(CAMERA_KEYS)
        self.world = BulletWorld()
        self._collision_debug = None
        self.world.setGravity(Vec3(0, 0, -9.81))
        try:
            self._base = _Application(windowType="none")
            self._root = self._base.render.attachNewNode("LoreEngine scene")
            if window or offscreen_size is not None:
                props = WindowProperties()
                props.setTitle(window_title)
                defaults = project.settings if project is not None else None
                size = offscreen_size or window_size or (defaults.resolution if defaults else (1024, 720))
                if offscreen_size is None:
                    props.setFullscreen(False)
                    use_fullscreen = fullscreen if fullscreen is not None else bool(defaults and defaults.fullscreen)
                    if use_fullscreen:
                        # Borderless fullscreen keeps the desktop's display mode and refresh rate.
                        self._base.makeDefaultPipe()
                        size = self._base.pipe.getDisplayWidth(), self._base.pipe.getDisplayHeight()
                        if min(size) <= 0:
                            raise RuntimeError("Panda3D could not determine the fullscreen desktop size")
                        props.setOrigin(0, 0)
                        props.setUndecorated(True)
                        props.setFixedSize(True)
                props.setSize(*size)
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
            if scene is not None:
                for _ in self.build_scene(scene, project):
                    pass
            if camera_controls:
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

    def build_scene(self, scene, project=None, *, strict_assets=False):
        """Build entities on the engine thread, yielding after each native entity."""
        self._project, self._strict_assets = project, strict_assets
        if project is not None:
            self.configure_rendering(project.settings)
        atmosphere = None
        reflection = None
        for entity in scene.entities():
            self._instantiate(entity, scene)
            if atmosphere is None:
                atmosphere = next((item for item in scene.components(entity.id) if isinstance(item, Atmosphere)), None)
            if reflection is None:
                reflection = next((item for item in scene.components(entity.id) if isinstance(item, ReflectionProbe)), None)
            yield
        self._light_scale = atmosphere.light_scale if atmosphere is not None else 1
        if atmosphere is not None:
            self._apply_atmosphere(atmosphere)
        if reflection is not None and self._pbr is not None:
            self._apply_reflection_probe(reflection)
        if self.window is not None and self._camera is None:
            raise ValueError("a graphical scene needs a Camera component")
        LOG.info("Started runtime scene with %d entities and %d rigid bodies", len(self._nodes), len(self._bodies))

    def clear_scene(self):
        """Release all scene resources while retaining the window, task and overlay."""
        self.show_collision_debug(False)
        self.disable_scripts()
        self._audio.close()
        self.input.clear()
        if self.window is not None:
            self._base.camera.reparentTo(self._base.render)
            self.view_camera.reparentTo(self._base.camera)
            self.view_camera.setPosHpr(0, 0, 0, 0, 0, 0)
            self._base.setBackgroundColor(0.075, 0.11, 0.18)
        for ghost in self._ghosts.values():
            self.world.removeGhost(ghost)
        for body in self._bodies:
            self.world.removeRigidBody(body)
        self._root.clearLight()
        self._root.removeNode()
        self._root = self._base.render.attachNewNode("LoreEngine scene")
        self._ghosts.clear()
        self._bodies.clear()
        self._ids_by_body.clear()
        self._nodes.clear()
        self._box_meshes.clear()
        self._names.clear()
        self._entity_lights.clear()
        self._contacts.clear()
        self._overlaps.clear()
        self._camera = None
        self._project = None
        self._accumulator = 0.0
        if self._pbr is not None:
            self._pbr.enable_fog = False
            self._pbr.env_map = None

    def configure_rendering(self, settings):
        """Enable the opt-in PBR path before constructing an authored scene."""
        self._shadow_quality = settings.shadow_quality if settings.render_pipeline == "pbr" else "off"
        if settings.render_pipeline == "legacy":
            if self._pbr is not None:
                raise ValueError("a running PBR game cannot switch to legacy rendering")
            return
        if self.window is None:
            raise RuntimeError("PBR rendering needs a graphics window")
        if self._pbr is None:
            from simplepbr import Pipeline

            self._pbr = Pipeline(render_node=self._base.render, window=self.window,
                                 camera_node=self.view_camera, taskmgr=self._base.taskMgr,
                                 msaa_samples=0, use_normal_maps=True, use_occlusion_maps=True,
                                 enable_shadows=self._shadow_quality != "off", exposure=settings.exposure)
            LOG.info("Enabled PBR rendering at %+g exposure stops", settings.exposure)
        else:
            self._pbr.exposure = settings.exposure
            self._pbr.enable_shadows = self._shadow_quality != "off"

    def _instantiate(self, entity, scene):
        transform = scene.component(entity.id, Transform)
        components = scene.components(entity.id)
        levels = next((item for item in components if isinstance(item, LodModels)), None)
        if levels is not None and not any(isinstance(item, ModelAsset) for item in components):
            raise ValueError(f"{entity.name}: LOD requires a primary model")
        body = next((component for component in components if isinstance(component, BoxBody)), None)
        proxy = next((component for component in components if isinstance(component, StaticCollision)), None)
        if body is not None and proxy is not None:
            raise ValueError(f"{entity.name}: choose a rigid body or static collision proxy")
        parent = self._root if entity.parent is None else self._nodes[entity.parent]
        if body is None and proxy is None:
            node = parent.attachNewNode(entity.name)
        else:
            ancestor = entity.parent
            while ancestor is not None:
                if any(isinstance(component, (BoxBody, StaticCollision)) for component in scene.components(ancestor)):
                    raise ValueError("physics bodies require root entities or non-physics ancestors")
                ancestor = scene.get(ancestor).parent
            if transform.scale != (1, 1, 1):
                raise ValueError("physics bodies require unit local scale")
            rigid = BulletRigidBodyNode(entity.name)
            if body is not None:
                rigid.addShape(BulletBoxShape(Vec3(*body.size) * 0.5))
                rigid.setMass(body.mass)
            else:
                rigid.addShape(BulletBoxShape(Vec3(*proxy.size) * 0.5),
                               TransformState.makePos(Vec3(*proxy.center)))
                rigid.setMass(0)
            node = parent.attachNewNode(rigid)
        self._apply_pose(node, transform)
        self._nodes[entity.id] = node
        self._names[entity.id] = entity.name
        if body is not None or proxy is not None:
            self.world.attachRigidBody(rigid)
            self._bodies.append(rigid)
            self._ids_by_body[rigid] = entity.id
        for component in components:
            if isinstance(component, BoxMesh):
                shared = self._box_meshes.get((component.size, component.segment_size))
                if shared is None:
                    shared = box_geometry(component.size, component.segment_size)
                    self._box_meshes[component.size, component.segment_size] = shared
                # A shallow node copy shares the mesh buffers while retaining
                # separate render state and the original entity hierarchy.
                mesh = node.attachNewNode(shared.makeCopy())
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
                if isinstance(component, DirectionalLight) and self._shadow_quality != "off":
                    size = 512 if self._shadow_quality == "low" else 1024
                    light.setShadowCaster(True, size, size)
                    light.getLens().setFilmSize(24 if self._shadow_quality == "low" else 32)
                    light.getLens().setNearFar(1, 80)
                path = node.attachNewNode(light)
                self._root.setLight(path)
                self._entity_lights.setdefault(entity.id, []).append(light)
            elif isinstance(component, ModelAsset):
                if levels is None:
                    self._load_model(node, entity.name, component)
                else:
                    if component.asset_id in levels.asset_ids:
                        raise ValueError(f"{entity.name}: LOD assets must differ from the primary model")
                    lod = LODNode(entity.name + " LOD")
                    lod_path = node.attachNewNode(lod)
                    for index, (asset_id, near, far) in enumerate(zip(
                        (component.asset_id, *levels.asset_ids),
                        (0, *levels.distances),
                        (*levels.distances, 1_000_000),
                    )):
                        level = lod_path.attachNewNode(f"LOD {index}")
                        self._load_model(level, entity.name, ModelAsset(asset_id))
                        lod.addSwitch(far, near)
            elif isinstance(component, TriggerBox):
                if body is not None:
                    raise ValueError("a trigger and a rigid body require separate entities")
                ghost = BulletGhostNode(entity.name + " trigger")
                ghost.addShape(BulletBoxShape(Vec3(*component.size) * 0.5))
                node.attachNewNode(ghost)
                self.world.attachGhost(ghost)
                self._ghosts[entity.id] = ghost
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
            if self._strict_assets:
                raise ValueError(f"{name}: {exc}") from exc
            self._warn(f"{name}: {exc}")

    def _apply_material(self, node, name, material):
        if material.tint is not None:
            node.setColorScale(*material.tint)
        if material.texture_id is not None and self._project is not None:
            try:
                path = self._project.path(material.texture_id, "texture")
                if sys.platform == "win32" and len(str(path)) >= 248:
                    from loreengine.assets.formats import read_texture_image

                    texture = Texture(path.name)
                    texture.load(read_texture_image(path))
                else:
                    texture = self._base.loader.loadTexture(Filename.fromOsSpecific(str(path)))
                node.setTexture(texture, 10)
            except (OSError, RuntimeError, ValueError) as exc:
                if self._strict_assets:
                    raise ValueError(f"{name}: {exc}") from exc
                self._warn(f"{name}: {exc}")

    @property
    def window(self):
        return self._base.win if self._base is not None else None

    @property
    def view_camera(self):
        return self._base.cam

    @property
    def scene_root(self):
        return self._root

    @property
    def overlay_root(self):
        return self._base.aspect2d

    def set_frame_driver(self, callback):
        self._frame_driver = callback

    def show_collision_debug(self, enabled):
        if enabled and self._collision_debug is None:
            debug = BulletDebugNode("Collision and triggers")
            debug.showWireframe(True)
            debug.showConstraints(False)
            debug.showBoundingBoxes(False)
            debug.showNormals(False)
            self._collision_debug = self._root.attachNewNode(debug)
            self.world.setDebugNode(debug)
            self._collision_debug.show()
        elif not enabled and self._collision_debug is not None:
            self.world.clearDebugNode()
            self._collision_debug.removeNode()
            self._collision_debug = None

    def _apply_atmosphere(self, settings):
        if self._pbr is not None:
            self._pbr.enable_fog = settings.density > 0
        fog = Fog("scene atmosphere")
        fog.setColor(*settings.color)
        fog.setExpDensity(settings.density)
        self._root.setFog(fog)
        if self.window is not None:
            self._base.setBackgroundColor(*settings.color)
        for group in self._entity_lights.values():
            for light in group:
                rgba = light.getColor()
                light.setColor((rgba.x * settings.light_scale, rgba.y * settings.light_scale,
                                rgba.z * settings.light_scale, rgba.w))

    def _apply_reflection_probe(self, probe):
        from simplepbr.envmap import EnvMap

        cubemap = Texture("static room reflection")
        cubemap.setupCubeMap(2, Texture.T_unsigned_byte, Texture.F_rgb)
        pixel = bytes(round(255 * channel * probe.strength) for channel in reversed(probe.color))
        cubemap.setRamImage(pixel * 24)
        self._pbr.env_map = EnvMap(cubemap, prefiltered_size=16, prefiltered_samples=4,
                                   blocking_prepare=True)

    def request_stop(self):
        self._base.taskMgr.stop()

    def hide_rigid_entity(self, entity_id):
        body = self._script_body(entity_id)
        if body in self._bodies:
            self.world.removeRigidBody(body)
            self._bodies.remove(body)
            self._ids_by_body.pop(body, None)
        self.entity_node(entity_id).hide()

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
        if self._pbr is not None:
            self._base.render.setShaderInput("camera_world_position", self.view_camera.getPos(self._base.render))
        self._base.graphicsEngine.renderFrame()
        return self._readback

    def position(self, entity_id) -> tuple[float, float, float]:
        return tuple(self._nodes[entity_id].getPos(self._root))

    def enable_scripts(self, scene, approved_sources):
        """Start one session from the compiled source snapshots approved by the caller."""
        if self._base is None or self._scripts is not None:
            raise RuntimeError("this runtime cannot start another script session")
        self._scripts = ScriptSession(self, self._warn)
        self._scripts.start(scene, approved_sources)

    def interact_script(self, entity_id):
        if self._scripts is not None:
            self._scripts.interact(entity_id)

    def disable_scripts(self):
        if self._scripts is not None:
            self._scripts.close()
            self._scripts = None

    def script_name(self, entity_id):
        return self._names[entity_id]

    def script_find(self, name):
        return next((entity_id for entity_id, current in self._names.items() if current == name), None)

    def script_transform(self, entity_id):
        node = self.entity_node(entity_id)
        quat = node.getQuat()
        return Transform(tuple(node.getPos()), (quat.getI(), quat.getJ(), quat.getK(), quat.getR()),
                         tuple(node.getScale()))

    def set_script_transform(self, entity_id, transform):
        if not isinstance(transform, Transform):
            raise TypeError("expected a Transform")
        node = self.entity_node(entity_id)
        body = node.node()
        if isinstance(body, BulletRigidBodyNode) and transform.scale != (1, 1, 1):
            raise ValueError("runtime rigid bodies require unit scale")
        self._apply_pose(node, transform)
        self._wake_body(body)

    def rotate_entity(self, entity_id, heading, pitch, roll):
        delta = _finite_vector((heading, pitch, roll), 3, "rotation")
        node = self.entity_node(entity_id)
        if any(delta):
            node.setHpr(node.getHpr() + Vec3(*delta))
            self._wake_body(node.node())

    @staticmethod
    def _wake_body(node):
        if isinstance(node, BulletRigidBodyNode):
            node.setTransformDirty()
            node.setActive(True)

    def _script_body(self, entity_id):
        node = self.entity_node(entity_id).node()
        if not isinstance(node, BulletRigidBodyNode):
            raise ValueError("entity has no rigid body")
        return node

    def script_velocity(self, entity_id):
        return tuple(self._script_body(entity_id).getLinearVelocity())

    def script_impulse(self, entity_id, impulse):
        body = self._script_body(entity_id)
        if body.getMass() <= 0:
            raise ValueError("impulse requires a dynamic body")
        body.setActive(True)
        body.applyCentralImpulse(Vec3(*_finite_vector(impulse, 3, "impulse")))

    def script_light(self, entity_id, color):
        rgba = _finite_vector(color, 4, "light color")
        if entity_id not in self._entity_lights:
            raise ValueError("entity has no light")
        for light in self._entity_lights[entity_id]:
            light.setColor((*[channel * self._light_scale for channel in rgba[:3]], rgba[3]))

    def script_audio(self, asset_id, *, project=None):
        self._play_audio(asset_id, "effects", project=project)

    def play_music(self, asset_id, *, loop=True):
        if type(loop) is not bool:
            raise ValueError("Music loop must be a boolean.")
        self._play_audio(asset_id, "music", loop=loop)

    def stop_music(self):
        self._audio.stop("music")

    def set_audio_paused(self, paused: bool):
        self._audio.set_paused(paused)

    def set_audio_gain(self, bus, gain):
        self._audio.set_gain(bus, gain)

    def get_audio_gain(self, bus):
        return self._audio.get_gain(bus)

    def _play_audio(self, asset_id, bus, *, loop=False, project=None):
        if self._base is None:
            raise RuntimeError("runtime is closed")
        project = self._project if project is None else project
        if project is None:
            raise RuntimeError("WAV audio requires a Windows project")
        self._audio.play(project.path(asset_id, "audio"), bus, loop=loop)

    def _dispatch_contacts(self):
        collisions = set()
        for manifold in self.world.getManifolds():
            first = self._ids_by_body.get(manifold.getNode0())
            second = self._ids_by_body.get(manifold.getNode1())
            if first is not None and second is not None and any(
                point.getDistance() <= 0 for point in manifold.getManifoldPoints()
            ):
                collisions.add(tuple(sorted((first, second))))
        overlaps = {
            (owner, self._ids_by_body[node])
            for owner, ghost in self._ghosts.items()
            for node in ghost.getOverlappingNodes() if node in self._ids_by_body
        }
        for base, current, previous in (
            ("collision", collisions, self._contacts), ("trigger", overlaps, self._overlaps),
        ):
            for suffix, changed in (("enter", current - previous), ("exit", previous - current)):
                phase = f"on_{base}_{suffix}"
                for first, second in sorted(changed):
                    self._scripts.contact(phase, first, second)
                    self._scripts.contact(phase, second, first)
        self._contacts, self._overlaps = collisions, overlaps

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
            if self._scripts is not None:
                self._scripts.step(FIXED_STEP)
            self.world.doPhysics(FIXED_STEP, 0)
            self.simulation_ticks += 1
            if self._scripts is not None:
                self._dispatch_contacts()
            self._accumulator -= FIXED_STEP
        if self._camera_controls and self._camera is not None:
            self._move_camera(elapsed)
        if self._pbr is not None:
            self._base.render.setShaderInput("camera_world_position", self.view_camera.getPos(self._base.render))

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
        elapsed = ClockObject.getGlobalClock().getDt()
        if self._frame_driver is None:
            self.advance(elapsed)
        else:
            self._frame_driver(elapsed)
        return task.cont

    def run(self) -> None:
        if self.window is None:
            raise RuntimeError("run requires an open graphical window")
        self._base.run()

    def close(self) -> None:
        self.show_collision_debug(False)
        self._frame_driver = None
        self.disable_scripts()
        self._audio.close()
        self._events.ignoreAll()
        self.input.clear()
        for ghost in self._ghosts.values():
            self.world.removeGhost(ghost)
        self._ghosts.clear()
        for body in self._bodies:
            self.world.removeRigidBody(body)
        self._bodies.clear()
        self._ids_by_body.clear()
        if self._base is not None:
            self._base.taskMgr.remove("LoreEngine runtime")
            if self._pbr is not None:
                self._base.taskMgr.remove("simplepbr update")
                self._pbr._filtermgr.cleanup()
                self._pbr = None
            self._root.clearLight()
            if self._readback is not None:
                self.window.clearRenderTextures()
                self._readback = None
            self._base.destroy()
            self._root.removeNode()
            self._nodes.clear()
            self._box_meshes.clear()
            self._names.clear()
            self._entity_lights.clear()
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
