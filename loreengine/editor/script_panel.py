"""Inspector controls for script attachment, source review and play preflight."""

from dataclasses import replace
import keyword
import re
from pathlib import Path

from PySide6.QtCore import QObject, QSaveFile, Qt
from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from loreengine.runtime.components import ScriptBinding
from loreengine.sdk.source import read_source


class _PythonHighlight(QSyntaxHighlighter):
    tokens = re.compile(r"""#[^\n]*|"[^"\n]*"|'[^'\n]*'|\b[A-Za-z_]\w*\b""")

    def __init__(self, editor):
        super().__init__(editor.document())
        self.dark = editor.palette().base().color().lightness() < 128

    def highlightBlock(self, text):
        for match in self.tokens.finditer(text):
            token = match.group()
            if token.startswith("#"):
                color = "#a1c793" if self.dark else "#426539"
            elif token.startswith(('"', "'")):
                color = "#f3be88" if self.dark else "#914809"
            elif keyword.iskeyword(token):
                color = "#c5aaff" if self.dark else "#654299"
            else:
                continue
            style = QTextCharFormat()
            style.setForeground(QColor(color))
            self.setFormat(match.start(), len(token), style)


def _diagnostic(relative, error):
    if isinstance(error, SyntaxError):
        return f"{relative}:{error.lineno}:{error.offset}: {error.msg}"
    return f"{relative}: {error}"


class ScriptControls(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.document = window.document
        self.approved = set()
        self.panel = QWidget()
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel()
        self.label.setWordWrap(True)
        layout.addWidget(self.label)
        controls = QHBoxLayout()
        self.attach = QPushButton("Attach Script…")
        self.edit = QPushButton("Edit Script…")
        controls.addWidget(self.attach)
        controls.addWidget(self.edit)
        layout.addLayout(controls)
        self.fields = QFormLayout()
        layout.addLayout(self.fields)
        window.inspector.layout().addRow("Behaviour", self.panel)
        self.attach.clicked.connect(self.attach_dialog)
        self.edit.clicked.connect(self.edit_dialog)
        self.document.selection_changed.connect(self.refresh)
        self.refresh()

    def binding(self):
        entity_id = self.document.selection
        if entity_id is not None:
            try:
                return self.document.scene.component(entity_id, ScriptBinding)
            except KeyError:
                pass
        return None

    def refresh(self, *_):
        while self.fields.rowCount():
            row = self.fields.takeRow(0)
            for item in (row.fieldItem, row.labelItem):
                if item is not None:
                    widget = item.widget()
                    widget.setObjectName("")
                    widget.hide()
                    # Return may be the event that triggered this refresh.
                    # Let Qt finish dispatching it before destroying the field.
                    widget.deleteLater()
        binding = self.binding()
        can_attach = self.document.project is not None and self.document.selection is not None
        self.attach.setEnabled(can_attach)
        self.edit.setEnabled(can_attach and binding is not None)
        if binding is None:
            self.label.setText("No script attached")
            return
        self.label.setText(binding.path)
        if self.document.project is None:
            return
        try:
            source = read_source(self.document.project, binding.path)
        except (OSError, ValueError, SyntaxError) as exc:
            self.label.setText(_diagnostic(binding.path, exc))
            return
        overrides = dict(binding.overrides)
        entity_id = self.document.selection
        for name, prop in source.properties.items():
            value = overrides.get(name, prop.default)
            field = QLineEdit(str(value))
            field.setObjectName("scriptProperty_" + name)
            field.returnPressed.connect(
                lambda field=field, name=name, prop=prop, entity_id=entity_id:
                self.commit_property(entity_id, name, prop, field.text())
            )
            self.fields.addRow(name, field)

    def attach_dialog(self):
        project = self.document.project
        folder = project.resolve("scripts")
        filename, _ = QFileDialog.getOpenFileName(self.window, "Attach project script", str(folder), "Python (*.py)")
        if filename:
            try:
                relative = Path(filename).resolve().relative_to(project.root).as_posix()
                self.attach_path(relative)
            except (OSError, ValueError, SyntaxError) as exc:
                self.window.projects.error("Could not attach script", _diagnostic(Path(filename).name, exc))

    def attach_path(self, relative):
        read_source(self.document.project, relative)
        self.document.edit_script(self.document.selection, ScriptBinding(relative))

    def commit_property(self, entity_id, name, prop, text):
        if self.document.selection != entity_id:
            return
        try:
            if prop.kind is bool:
                values = {"true": True, "false": False}
                if text.lower() not in values:
                    raise ValueError("enter True or False")
                value = values[text.lower()]
            else:
                value = prop.kind(text)
            value = prop.validate(value)
        except (TypeError, ValueError) as exc:
            self.window.projects.error(f"Invalid {name}", exc)
            return
        binding = self.binding()
        overrides = dict(binding.overrides)
        overrides[name] = value
        self.document.edit_script(entity_id, replace(binding, overrides=tuple(overrides.items())))

    def edit_dialog(self):
        binding = self.binding()
        if binding is None:
            return
        try:
            path = self.document.project.resolve(binding.path)
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, ValueError) as exc:
            self.window.projects.error("Could not read script", exc)
            return
        dialog = QDialog(self.window)
        dialog.setWindowTitle(binding.path)
        dialog.resize(720, 560)
        layout = QVBoxLayout(dialog)
        editor = QPlainTextEdit(text)
        editor.setFont(QFont("Consolas", 11))
        highlighter = _PythonHighlight(editor)
        layout.addWidget(editor)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec():
            try:
                self.save_source(binding.path, editor.toPlainText())
            except (OSError, ValueError) as exc:
                self.window.projects.error("Could not save script", exc)
        highlighter.setDocument(None)

    def save_source(self, relative, text):
        path = self.document.project.resolve(relative)
        output = QSaveFile(str(path))
        data = text.encode("utf-8")
        if not output.open(QSaveFile.OpenModeFlag.WriteOnly) or output.write(data) != len(data) or not output.commit():
            raise OSError(output.errorString())
        self.refresh()
        self.window.projects.log(f"Saved script: {relative}")

    def prepare(self, *, scenes=None):
        sources = {}
        for scene in (self.document.scene,) if scenes is None else scenes:
            for entity in scene.entities():
                for binding in scene.components(entity.id):
                    if not isinstance(binding, ScriptBinding) or binding.path in sources:
                        continue
                    if self.document.project is None:
                        self.window.projects.warn("Script attachments require an open project.")
                        return None
                    try:
                        sources[binding.path] = read_source(self.document.project, binding.path)
                    except (OSError, ValueError, SyntaxError) as exc:
                        self.window.projects.warn(_diagnostic(binding.path, exc))
                        return None
        if not sources:
            return sources
        root = self.document.project.root
        pending = [source for source in sources.values() if (root, source.relative, source.digest) not in self.approved]
        if pending and not self.confirm_sources(pending):
            self.window.projects.log("Play cancelled. No scripts were run.")
            return None
        self.approved.update((root, source.relative, source.digest) for source in pending)
        return sources

    def confirm_sources(self, sources):
        dialog = QMessageBox(self.window)
        dialog.setWindowTitle("Review project scripts")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText("Run these trusted Python scripts in Play? They run with your user permissions.")
        dialog.setInformativeText("\n".join(source.relative for source in sources))
        dialog.setDetailedText("\n\n".join(f"{source.relative}\n{source.digest}\n\n{source.text}" for source in sources))
        dialog.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
        dialog.button(QMessageBox.StandardButton.Ok).setText("Run Trusted Scripts")
        return dialog.exec() == QMessageBox.StandardButton.Ok
