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

from .menu import BACKGROUND, PANEL, ScreenArt
from .room import DOOR, SPAWN, is_room_scene
from .scenes import SCENES, approved_room_sources, migrate_legacy_rooms, project_graph, story_scenes, validate_camera
from .session import RoomSession
from .story_menus import StoryMenus, prepare_menus
from .story_mode import StoryWindow, load_slot
from .window import GameWindow


LOG = logging.getLogger(__name__)
ENTITIES_PER_FRAME = 8
BUILD_BUDGET = 0.004
ART_PREVIEW_SECONDS = 0.35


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
                 audio=None, cues=None, cue_root=None, identity=None, menus=False, notice_root=None):
        self.startup, self.root, self.approvals = startup, root, approvals or {}
        self.save_dir, self.graph, self.resume = save_dir, graph, resume
        self.audio, self.cues, self.cue_root = audio, cues, cue_root
        self.identity = identity
        self.menus = menus and root is not None and startup == "story"
        self.notice_root = notice_root

    def open_project(self):
        project = Project.open(self.root) if self.root is not None else None
        if self.identity is not None and (project.scene_id, project.project_id) != self.identity:
            raise ValueError("The game project does not match its startup configuration.")
        return project

    def open_slot(self, project):
        graph = self.graph if project is None else project_graph(project, read_json(project.resolve("story.json")))
        for warning in graph.warnings:
            LOG.warning("%s", warning)
        return StorySlot(self.save_dir, graph)

    def prepare_menu(self):
        project = self.open_project()
        return prepare_menus(project, self.open_slot(project), self.notice_root)

    def prepare(self, request):
        project = self.open_project()
        story, slot, saved, checkpoint = None, None, None, False
        if self.startup == "story":
            if request is None:
                slot = self.open_slot(project)
                story = Story(slot.graph)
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
        self.authored_loading = False
        self.overlay = DirectFrame(parent=runtime.overlay_root, frameSize=(-8, 8, -1.1, 1.1),
                                   frameColor=BACKGROUND)
        self.art = ScreenArt(self.overlay)
        self.loading_panel = DirectFrame(parent=self.overlay, frameSize=(-1.02, 1.02, -0.69, 0.69),
                                         frameColor=PANEL)
        self.title = OnscreenText(parent=self.loading_panel, pos=(0, 0.49), scale=0.07, wordwrap=24,
                                  fg=(0.98, 0.78, 0.42, 1))
        self.copy = OnscreenText(parent=self.loading_panel, pos=(0, 0.12), scale=0.05, wordwrap=32,
                                 fg=(0.92, 0.95, 0.93, 1))
        self.status = OnscreenText(parent=self.loading_panel, pos=(0, -0.24), scale=0.046, wordwrap=36,
                                   fg=(0.92, 0.95, 0.93, 1))
        self.controls = OnscreenText(parent=self.loading_panel, pos=(0, -0.55), scale=0.043,
                                    fg=(0.92, 0.95, 0.93, 1))
        self.menus = StoryMenus(self) if source.menus else None
        self.events = DirectObject()
        self.events.accept("r", self.retry)
        self.events.accept("q", self.quit_loading)
        if self.menus is not None:
            self.events.accept("escape", self.escape_menu)
        self.events.accept("window-event", self.resize)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="LoreEngine scene data")
        self.resize(runtime.window)
        self.begin()

    def begin(self, request=None):
        self.request, self.failed = request, False
        self.opening_menu = self.menus is not None and self.menus.data is None
        if self.menus is not None:
            self.menus.ui.hide()
        data = self.menus.data if self.menus is not None else None
        image = data.images.get("loading") if data else None
        self.art.show(image, self.runtime.window)
        self.authored_loading = bool(data and self.menus.route("loading"))
        self.display_until = perf_counter() + (ART_PREVIEW_SECONDS if image is not None or self.authored_loading else 0)
        self.title.setText((data.presentation.loading_title if data else "") or
                           ("Loading game" if self.opening_menu else "Loading scene"))
        self.copy.setText(data.presentation.loading_text if data else "")
        self.status.setText("Preparing project…" if self.opening_menu else "Preparing scene data…")
        self.controls.setText("Q Quit")
        self.release_scene()
        if self.authored_loading:
            self.overlay.hide()
            stop = self.runtime.request_stop
            self.menus.show(self.title.getText(), self.copy.getText(), [], screen="loading", route="loading",
                            commands={"quit": stop},
                            bindings={"loading.status": (self.status.getText(), None, ()),
                                      "loading.progress": (0, None, ())})
        else:
            self.overlay.show()
        self.runtime.set_frame_driver(self.update)
        self.future = (self.executor.submit(self.source.prepare_menu) if self.opening_menu
                       else self.executor.submit(self.source.prepare, request))

    def resize(self, window):
        if window == self.runtime.window and window.getYSize():
            self.loading_panel.setSx(min(1, window.getXSize() / window.getYSize() / 1.05))
            self.art.resize(window)

    def enter_main_menu(self):
        if self.session is not None:
            self.release_scene()
        self.runtime.set_frame_driver(self.update)
        self.request, self.failed = None, False
        self.overlay.hide()
        self.art.show(None, self.runtime.window)

    def escape_menu(self):
        if self.session is None:
            self.menus.escape()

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
        if self.failed or self.authored_loading or not self.overlay.isHidden():
            self.runtime.request_stop()

    def update(self, seconds):
        if self.menus is not None and self.menus.data is not None:
            self.menus.settings.tick()
        if self.failed:
            return
        if self.overlay.isHidden() and not self.authored_loading:
            if self.menus is not None and self.menus.ui.visible:
                return
            if self.hud is None:
                if self.menus is None:
                    self.runtime.advance(seconds)
            else:
                if self.menus is not None and self.session.paused:
                    self.menus.pause()
                    return
                self.hud.update(seconds)
                if isinstance(self.hud, StoryWindow) and self.hud.pending is not None:
                    story, saved, checkpoint = self.hud.pending
                    self.begin((story, self.hud.slot, saved, checkpoint))
            return
        try:
            if self.future is not None:
                if not self.future.done():
                    return
                prepared = self.future.result()
                self.future = None
                if self.opening_menu:
                    self.overlay.hide()
                    if self.source.resume:
                        self.menus.data = prepared
                        self.menus.init_settings()
                        self.begin()
                    else:
                        self.menus.start(prepared)
                    return
                self.prepared = prepared
                scene = self.prepared.scene
                self.builder = self.runtime.build_scene(scene, self.prepared.project, strict_assets=True)
                self.built, self.total = 0, len(scene.entities())
                self.show_progress()
                return
            if self.builder is not None:
                deadline = perf_counter() + BUILD_BUDGET
                for _ in range(ENTITIES_PER_FRAME):
                    if next(self.builder, False) is False:
                        self.builder = None
                        break
                    self.built += 1
                    if perf_counter() >= deadline:
                        break
                self.show_progress()
            if self.builder is None and perf_counter() >= self.display_until:
                self.activate(self.prepared)
                self.prepared = self.request = None
        except Exception as exc:
            LOG.exception("Scene load failed")
            self.future = self.builder = self.prepared = None
            self.release_scene()
            self.runtime.set_frame_driver(self.update)
            self.failed = True
            self.authored_loading = False
            self.title.setText("Could not load scene")
            self.status.setText(str(exc)[:260])
            self.controls.setText("R Retry    Q Quit")
            if self.menus is not None:
                self.overlay.hide()
                self.menus.failure(str(exc)[:1000])

    def show_progress(self):
        message = f"{self.prepared.name}\nBuilding scene: {self.built} of {self.total} entities"
        self.status.setText(message)
        if self.authored_loading:
            self.menus.ui.widgets.sync_value("loading.status", message)
            self.menus.ui.widgets.sync_value("loading.progress", self.built / self.total if self.total else 1)

    def activate(self, data):
        runtime = self.runtime
        if self.source.startup != "scene":
            spawn = tuple(runtime.view_camera.getPos(runtime.scene_root))
            heading, pitch, _ = runtime.view_camera.getHpr(runtime.scene_root)
            if data.room_layout:
                if data.project is None or data.project.settings.world_signs:
                    add_signs(runtime.scene_root)
                if not any(spawn):
                    spawn = SPAWN
            scene_key = data.story.scene if data.story else "room"
            scripted = data.room_layout and any(isinstance(part, ScriptBinding) for part in data.scene.components(DOOR))
            self.session = RoomSession(runtime, data.cues, scene=scene_key, audio_project=data.audio,
                                       scripted_door=scripted, room_layout=data.room_layout, spawn=spawn,
                                       saved=None if data.checkpoint else data.saved,
                                       carried=data.saved if data.checkpoint else None,
                                       settings=data.project.settings if data.project is not None else None)
            self.session.ui_available = bool(self.menus is not None and
                                             "script" in dict(self.menus.presentation.story_layouts))
            if data.saved is None or data.checkpoint:
                self.session.look(heading, pitch)
        if data.sources:
            runtime.enable_scripts(data.scene, data.sources)
        if data.story is not None:
            chapter_autosave = self.menus is not None and self.menus.presentation.autosave == "chapter_entry"
            self.hud = StoryWindow(self.session, data.story, data.slot, debug=self.debug, managed=True,
                                   authored=data.project is not None, menus=self.menus,
                                   chapter_autosave=chapter_autosave,
                                   presentation=self.menus.presentation if self.menus is not None else None,
                                   project=data.project, images=self.menus.data.images if self.menus is not None else None)
            if self.menus is not None:
                self.menus.settings.apply()
            if data.checkpoint:
                self.hud.record_chapter_entry()
        elif self.session is not None:
            self.hud = GameWindow(self.session)
        runtime.set_frame_driver(self.update)
        self.overlay.hide()
        self.art.show(None, runtime.window)
        if self.authored_loading:
            self.menus.ui.hide()
            self.authored_loading = False
        LOG.info("Loaded scene %s", data.name)

    def close(self):
        self.events.ignoreAll()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.release_scene()
        self.runtime.set_frame_driver(None)
        if self.menus is not None:
            if self.menus.data is not None:
                self.menus.settings.flush()
                self.menus.settings.capture.ignoreAll()
            self.menus.ui.destroy()
        for widget in (self.title, self.copy, self.status, self.controls, self.loading_panel, self.overlay):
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
