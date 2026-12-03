"""Review a local prop proposal before adding it to the asset browser."""

from queue import Empty, SimpleQueue
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QComboBox, QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout

from loreengine.assets.project import Project, Provenance
from loreengine.intelligence.asset_proposal import request_prop
from loreengine.intelligence.ollama import Ollama
from loreengine.intelligence.prop_package import add_prop
from loreengine.intelligence.prop_mesh import write_model
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import AmbientLight, Camera, ModelAsset, PointLight
from loreengine.runtime.scene import Scene, Transform


def _preview(draft, finish, project):
    with TemporaryDirectory(dir=project.root, prefix=".prop-preview-") as temporary:
        directory = Path(temporary)
        mesh = write_model(directory / "mesh", "draft", draft.parts, finish=finish)
        scene = Scene()
        staged = Project.create(directory / "preview", scene, settings=project.settings)
        record = staged.import_asset(mesh, Provenance("LoreEngine", "Generated preview", "Project terms", "Draft"))
        root = scene.create(draft.name)
        scene.add_component(root.id, ModelAsset(record.id))
        return _render_preview(scene, staged, root.id)


def _render_preview(scene, project, root_id):
    scene.add_component(scene.create("Preview camera").id, Camera())
    scene.add_component(scene.create("Preview light").id, AmbientLight((0.85, 0.85, 0.85, 1)))
    key = scene.create("Preview key light")
    scene.set_transform(key.id, Transform((2, -4, 5)))
    scene.add_component(key.id, PointLight((0.8, 0.75, 0.7, 1)))
    with Runtime(scene, window=False, offscreen_size=(400, 300), project=project) as runtime:
        root = runtime.entity_node(root_id)
        low, high = root.getTightBounds(runtime.scene_root)
        center = (low + high) * 0.5
        radius = (high - low).length()
        camera = runtime.view_camera
        camera.setPos(center.x + radius, center.y - radius * 1.4, center.z + radius)
        camera.lookAt(center)
        texture = runtime.render_texture()
        pixels = bytes(texture.getRamImageAs("BGR"))
        return QPixmap.fromImage(QImage(pixels, 400, 300, 1200, QImage.Format.Format_BGR888).mirrored(False, True))


def open_asset_assistant(window):
    controls = window.projects
    project = controls.project
    if project is None or window.viewport.playing:
        return
    dialog = QDialog(window)
    dialog.setWindowTitle("Local Asset Assistant")
    layout = QVBoxLayout(dialog)
    prompt = QLineEdit(placeholderText="Describe a prop, such as a wooden shipping crate")
    prompt.setMaxLength(1000)
    generate = QPushButton("Generate draft")
    accept = QPushButton("Add prefab to project")
    accept.setEnabled(False)
    finish = QComboBox()
    finish.addItem("Wood grain", "wood")
    finish.addItem("Brushed metal", "metal")
    status = QLabel("Review the shape and choose a surface finish.")
    status.setWordWrap(True)
    image = QLabel()
    for widget in (prompt, generate, status, image, finish, accept):
        layout.addWidget(widget)
    results = SimpleQueue()
    cancelled = Event()
    timer = QTimer(dialog, interval=50)
    draft = None

    def start():
        nonlocal draft
        draft = None
        accept.setEnabled(False)
        generate.setEnabled(False)
        image.clear()
        status.setText("Generating with local Ollama…")
        text = prompt.text()

        def run():
            try:
                results.put((request_prop(Ollama(), text, cancelled), None))
            except (ValueError, RecursionError) as exc:
                results.put((None, str(exc)))

        Thread(target=run, daemon=True).start()
        timer.start()

    def poll():
        nonlocal draft
        try:
            draft, error = results.get_nowait()
        except Empty:
            return
        timer.stop()
        generate.setEnabled(True)
        if error:
            status.setText(error)
        elif draft is not None:
            refresh_preview()

    def refresh_preview():
        if draft is None:
            return
        accept.setEnabled(False)
        image.clear()
        try:
            image.setPixmap(_preview(draft, finish.currentData(), project))
        except (OSError, ValueError, RuntimeError, AssertionError) as exc:
            status.setText(f"Preview failed: {exc}")
            return
        status.setText(f"{draft.name} · {len(draft.parts)} parts. Review before adding.")
        accept.setEnabled(True)

    def save():
        if draft is None or controls.project is not project:
            return
        try:
            record = add_prop(project, draft, finish.currentData())
        except (OSError, ValueError) as exc:
            status.setText(str(exc))
            return
        controls.asset_dirty = True
        controls.update_browser(record.id)
        dialog.accept()

    status.setTextFormat(Qt.TextFormat.PlainText)
    generate.clicked.connect(start)
    timer.timeout.connect(poll)
    accept.clicked.connect(save)
    finish.currentIndexChanged.connect(refresh_preview)
    dialog.finished.connect(lambda _: (timer.stop(), cancelled.set()))
    window.viewport.close_preview()
    try:
        dialog.exec()
    finally:
        window.viewport.reload()
