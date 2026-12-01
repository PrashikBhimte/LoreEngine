"""Editor controls for the separate standalone build process."""

import sys

from PySide6.QtCore import QObject, QProcess
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel, QLineEdit, QPushButton, QSpinBox,
)

from loreengine.gameplay.room import is_room_scene
from loreengine.gameplay.scenes import playback_scenes


class ExportControls(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.action = window._action("Export Standalone…", self.open_dialog)
        for action in window.menuBar().actions():
            if action.text() == "Project":
                action.menu().addAction(self.action)
                break

    def active(self):
        return self.process.state() != QProcess.ProcessState.NotRunning

    def sync(self):
        self.action.setEnabled(self.window.document.project is not None and
                               not self.window.viewport.playing and not self.active())

    def open_dialog(self):
        window = self.window
        if window.projects.dirty():
            window.projects.warn("Save Project before exporting.")
            return
        project = window.document.project
        dialog = QDialog(window)
        dialog.setWindowTitle("Export Standalone")
        layout = QFormLayout(dialog)
        startup = QComboBox()
        startup.addItem("Project scene", "scene")
        if is_room_scene(project.scene):
            startup.addItem("First-person room", "room")
        if window.story.data is not None or window.story.load_error:
            startup.addItem("Project story", "story")
            startup.setCurrentIndex(startup.count() - 1)
        width = QSpinBox(minimum=320, maximum=3840, value=project.settings.width)
        height = QSpinBox(minimum=240, maximum=2160, value=project.settings.height)
        width.setEnabled(not project.settings.fullscreen)
        height.setEnabled(not project.settings.fullscreen)
        destination = QLineEdit(placeholderText="Folder that will contain the export")
        icon = QLineEdit(placeholderText="Default application icon")
        choose_icon = QPushButton("Choose icon…")

        def browse_icon():
            path, _ = QFileDialog.getOpenFileName(dialog, "Choose a game icon", icon.text(), "PNG images (*.png)")
            if path:
                icon.setText(path)

        choose_icon.clicked.connect(browse_icon)
        system_runtime = QCheckBox("Require Microsoft's x64 runtime on the target")
        choose = QPushButton("Browse…")
        choose.clicked.connect(lambda: self.choose_output(dialog, destination))
        mode = QLabel("Borderless fullscreen" if project.settings.fullscreen else "Windowed")
        for label, control in (("Startup", startup), ("Display mode", mode),
                               ("Windowed width", width), ("Windowed height", height),
                               ("Destination parent", destination), ("", choose),
                               ("Game folder and EXE", QLabel(f"{project.name} / {project.name}.exe")),
                               ("Game icon", icon), ("", choose_icon),
                               ("Windows runtime", system_runtime)):
            layout.addRow(label, control)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Build test export")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if not destination.text().strip():
            window.projects.warn("Choose a destination parent folder.")
            return
        mode = startup.currentData()
        if mode == "story" and window.story.graph is None:
            window.projects.warn("Fix the findings in Story Tools → Validation before exporting Project story.")
            return
        sources = window.scripts.prepare(scenes=playback_scenes(project, mode, window.story.graph))
        if sources is None:
            return
        self.start(project.root, destination.text().strip(), mode,
                   width.value(), height.value(), sources, system_vc_runtime=system_runtime.isChecked(),
                   output_parent=True, icon=icon.text().strip() or None)

    @staticmethod
    def choose_output(dialog, destination):
        path = QFileDialog.getExistingDirectory(dialog, "Choose the destination parent", destination.text())
        if path:
            destination.setText(path)

    def start(self, root, destination, startup, width, height, sources, *, system_vc_runtime=False,
              output_parent=False, icon=None):
        args = ["-m", "loreengine.exporter.build", str(root), str(destination),
                "--startup", startup, "--resolution", str(width), str(height)]
        for relative, source in sources.items():
            args.extend(["--approved-source", f"{relative}={source.digest}"])
        if system_vc_runtime:
            args.append("--system-vc-runtime")
        if output_parent:
            args.append("--output-parent")
        if icon is not None:
            args.extend(["--icon", str(icon)])
        self.window.projects.log(f"Building Windows test export: {destination}")
        self.process.start(sys.executable, args)
        self.sync()

    def read_output(self):
        message = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace").strip()
        if message:
            self.window.projects.log(message)

    def finished(self, code, _):
        self.read_output()
        self.window.projects.log("Export complete." if code == 0 else f"Export failed ({code}).")
        self.sync()

    def failed(self, _):
        self.window.projects.warn(self.process.errorString())
        self.sync()
