"""Prepare project data off-thread and activate it in a persistent Panda3D window."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import logging
from time import perf_counter

from direct.gui.DirectGui import DirectFrame, OnscreenText
from direct.showbase.DirectObject import DirectObject
from panda3d.core import TextNode

from loreengine.assets.project import Project, read_json
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Story
from loreengine.runtime.components import ScriptBinding
from loreengine.runtime.scene import Scene

from .room import DOOR, SPAWN, is_room_scene
from .scenes import SCENES, approved_room_sources, migrate_legacy_rooms, project_graph, story_scenes, validate_camera
from .session import RoomSession
from .story_mode import StoryWindow, load_slot
from .window import GameWindow


LOG = logging.getLogger(__name__)
ENTITIES_PER_FRAME = 8
BUILD_BUDGET = 0.004


@dataclass(frozen=True)
class PreparedScene:
    project: Project | None
    scene: Scene
    name: str
    sources: dict
    audio: Project | None
    cues: dict
    story: Story | None
    slot: StorySlot | None
    saved: dict | None
    checkpoint: bool
    room_layout: bool


class GameSource:
    def __init__(self, startup, *, root=None, approvals=None, save_dir=None, graph=None, resume=False,
                 audio=None, cues=None, cue_root=None, identity=None):
        self.startup, self.root, self.approvals = startup, root, approvals or {}
        self.save_dir, self.graph, self.resume = save_dir, graph, resume
        self.audio, self.cues, self.cue_root = audio, cues, cue_root
        self.identity = identity

    def prepare(self, request):
        project = Project.open(self.root) if self.root is not None else None
        if self.identity is not None and (project.scene_id, project.project_id) != self.identity:
            raise ValueError("The game project does not match its startup configuration.")
        story, slot, saved, checkpoint = None, None, None, False
        if self.startup == "story":
            if request is None:
                graph = self.graph if project is None else project_graph(project, read_json(project.resolve("story.json")))
                for warning in graph.warnings:
                    LOG.warning("%s", warning)
                slot = StorySlot(self.save_dir, graph)
                story = Story(graph)
                if self.resume:
                    try:
                        story, saved = load_slot(slot, authored=project is not None)
                    except (OSError, ValueError) as exc:
                        LOG.warning("Could not load story save: %s. Trying chapter checkpoint.", exc)
                        story, saved = load_slot(slot, checkpoint=True, authored=project is not None)
            else:
                story, slot, saved, checkpoint = request
                if project is not None:
                    migrate_legacy_rooms(project, story.graph.document)

        if project is None:
            key = story.scene if story else "room"
            scene, name = SCENES[key](), key.capitalize()
        else:
            if story is not None:
                item = story_scenes(project).get(story.scene)
                if item is None:
                    raise ValueError(f"Missing scene destination: {story.scene}")
            else:
                scene_id = project.startup_scene_id if self.startup == "scene" else project.scene_id
                item = project.scenes[scene_id]
            scene, name = item.scene, item.name
        validate_camera(scene, f"Scene {name}")
        room_layout = is_room_scene(scene)
        if self.startup == "room" and not room_layout:
            raise ValueError("Project does not contain the expected first-person room.")
        sources = {}
        if project is not None:
            messages = project.scene_diagnostics(scene)
            if messages:
                raise ValueError("\n".join(messages))
            sources = approved_room_sources(project, self.approvals, scenes=(scene,))
        audio, cues = self.audio, self.cues
        if self.cue_root is not None:
            audio = Project.open(self.cue_root)
            cues = {item.name: item.id for item in audio.assets.values()}
            for key in ("key", "door", "switch"):
                if key not in cues:
                    raise ValueError(f"Missing standalone audio cue: {key}")
                audio.path(cues[key], "audio")
        return PreparedScene(project, scene, name, sources, audio, cues or {}, story, slot, saved, checkpoint, room_layout)


class LoadingGame:
    def __init__(self, runtime, source, *, debug=False):
        self.runtime, self.source, self.debug = runtime, source, debug
        self.session = self.hud = None
        self.future = self.builder = self.prepared = None
        self.request = None
        self.failed = False
        self.overlay = DirectFrame(parent=runtime.overlay_root, frameSize=(-4, 4, -1.1, 1.1),
                                   frameColor=(0.07, 0.11, 0.13, 1))
        self.title = OnscreenText(parent=self.overlay, pos=(0, 0.27), scale=0.085, fg=(0.98, 0.78, 0.42, 1))
        self.status = OnscreenText(parent=self.overlay, pos=(0, 0.06), scale=0.046, wordwrap=36,
                                   fg=(0.92, 0.95, 0.93, 1))
        self.controls = OnscreenText(parent=self.overlay, pos=(0, -0.7), scale=0.043, fg=(0.92, 0.95, 0.93, 1))
        self.events = DirectObject()
        self.events.accept("r", self.retry)
        self.events.accept("q", self.quit_loading)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="LoreEngine scene data")
        self.begin()

    def begin(self, request=None):
        self.request, self.failed = request, False
        self.title.setText("Loading scene")
        self.status.setText("Preparing scene data…")
        self.controls.setText("Q Quit")
        self.overlay.show()
        self.release_scene()
        self.runtime.set_frame_driver(self.update)
        self.future = self.executor.submit(self.source.prepare, request)

    def release_scene(self):
        self.runtime.disable_scripts()
        if self.hud is not None:
            self.hud.close()
            self.hud = None
        if self.session is not None:
            self.session.close()
            self.session = None
        self.runtime.clear_scene()

    def retry(self):
        if self.failed:
            self.begin(self.request)

    def quit_loading(self):
        if not self.overlay.isHidden():
            self.runtime.request_stop()

    def update(self, seconds):
        if self.failed:
            return
        if self.overlay.isHidden():
            if self.hud is None:
                self.runtime.advance(seconds)
            else:
                self.hud.update(seconds)
                if isinstance(self.hud, StoryWindow) and self.hud.pending is not None:
                    story, saved, checkpoint = self.hud.pending
                    self.begin((story, self.hud.slot, saved, checkpoint))
            return
        try:
            if self.future is not None:
                if not self.future.done():
                    return
                self.prepared = self.future.result()
                self.future = None
                scene = self.prepared.scene
                self.builder = self.runtime.build_scene(scene, self.prepared.project, strict_assets=True)
                self.built, self.total = 0, len(scene.entities())
                self.show_progress()
                return
            deadline = perf_counter() + BUILD_BUDGET
            for _ in range(ENTITIES_PER_FRAME):
                if next(self.builder, False) is False:
                    self.activate(self.prepared)
                    self.builder = self.prepared = self.request = None
                    return
                self.built += 1
                if perf_counter() >= deadline:
                    break
            self.show_progress()
        except Exception as exc:
            LOG.exception("Scene load failed")
            self.future = self.builder = self.prepared = None
            self.release_scene()
            self.runtime.set_frame_driver(self.update)
            self.failed = True
            self.title.setText("Could not load scene")
            self.status.setText(str(exc)[:260])
            self.controls.setText("R Retry    Q Quit")

    def show_progress(self):
        self.status.setText(f"{self.prepared.name}\nBuilding scene: {self.built} of {self.total} entities")

    def activate(self, data):
        runtime = self.runtime
        if self.source.startup != "scene":
            spawn = tuple(runtime.view_camera.getPos(runtime.scene_root))
            heading, pitch, _ = runtime.view_camera.getHpr(runtime.scene_root)
            if data.room_layout:
                add_signs(runtime.scene_root)
                if not any(spawn):
                    spawn = SPAWN
            scene_key = data.story.scene if data.story else "room"
            scripted = data.room_layout and any(isinstance(part, ScriptBinding) for part in data.scene.components(DOOR))
            self.session = RoomSession(runtime, data.cues, scene=scene_key, audio_project=data.audio,
                                       scripted_door=scripted, room_layout=data.room_layout, spawn=spawn,
                                       saved=None if data.checkpoint else data.saved,
                                       carried=data.saved if data.checkpoint else None)
            if data.saved is None or data.checkpoint:
                self.session.look(heading, pitch)
        if data.sources:
            runtime.enable_scripts(data.scene, data.sources)
        if data.story is not None:
            self.hud = StoryWindow(self.session, data.story, data.slot, debug=self.debug, managed=True,
                                   authored=data.project is not None)
            if data.checkpoint:
                self.hud.save(checkpoint=True, sync=False)
        elif self.session is not None:
            self.hud = GameWindow(self.session)
        runtime.set_frame_driver(self.update)
        self.overlay.hide()
        LOG.info("Loaded scene %s", data.name)

    def close(self):
        self.events.ignoreAll()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.release_scene()
        self.runtime.set_frame_driver(None)
        for widget in (self.title, self.status, self.controls, self.overlay):
            widget.destroy()


def add_signs(root):
    for label, position, scale in (
        ("EXIT", (0, 4.80, 2.88), 0.23),
        ("SWITCH", (3.60, 4.74, 1.92), 0.11),
        ("NOTE", (2.55, 0.46, 0.90), 0.12),
        ("KEY", (-2.80, -0.84, 0.92), 0.13),
    ):
        text = TextNode(label)
        text.setText(label)
        text.setAlign(TextNode.ACenter)
        text.setTextColor(0.97, 0.78, 0.43, 1)
        sign = root.attachNewNode(text)
        sign.setPos(*position)
        sign.setScale(scale)
