"""Qt proposal review, with provider I/O isolated from the editor thread."""

from queue import Empty, Queue
from threading import Event, Thread

from PySide6.QtCore import QObject, QTimer, Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from loreengine.intelligence.ollama import MODEL, Ollama
from loreengine.intelligence.proposal import capture, validate


def _generate(provider, request, stop, result):
    try:
        result.put((provider.propose(request.messages, request.schema, stop), None))
    except Exception as exc:
        result.put((None, str(exc)))


class Assistant(QObject):
    def __init__(self, window, provider=None):
        super().__init__(window)
        self.window = window
        self.provider = provider if provider is not None else Ollama()
        self.job = None
        self.proposal = None
        self.timer = QTimer(self, interval=35)
        self.timer.timeout.connect(self.poll)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        self.status = QLabel(f"Local Ollama | {MODEL}")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Describe the selected entity’s behavior")
        self.generate = QPushButton("Generate proposal")
        self.cancel = QPushButton("Cancel request")
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.approve = QPushButton("Apply reviewed diff")
        for widget in (self.status, self.prompt, self.generate, self.cancel, self.preview, self.approve):
            layout.addWidget(widget)
        self.generate.clicked.connect(self.request)
        self.cancel.clicked.connect(self.cancel_request)
        self.approve.clicked.connect(self.apply)
        dock = window._dock("Local Assistant", panel, Qt.DockWidgetArea.RightDockWidgetArea)
        window.tabifyDockWidget(window.findChild(type(dock), "Inspector"), dock)
        dock.hide()
        window.view_menu.addAction(dock.toggleViewAction())
        self.sync()

    def sync(self):
        document = self.window.document
        ready = document.project is not None and document.selection is not None and not self.window.viewport.playing
        self.generate.setEnabled(ready and self.job is None)
        self.cancel.setEnabled(self.job is not None and not self.job[1].is_set())
        self.approve.setEnabled(ready and self.proposal is not None and self.job is None)

    def request(self):
        if not self.generate.isEnabled():
            return
        self.proposal = None
        self.preview.clear()
        try:
            request = capture(self.window.document, self.prompt.text())
        except (OSError, ValueError) as exc:
            self.status.setText(str(exc))
            self.sync()
            return
        stop, result = Event(), Queue()
        self.job = request, stop, result
        Thread(target=_generate, args=(self.provider, request, stop, result), daemon=True).start()
        self.status.setText("Waiting for local Ollama…")
        self.timer.start()
        self.sync()

    def cancel_request(self):
        if self.job is not None:
            self.job[1].set()
            self.status.setText("Cancelled. Waiting for the connection to finish.")
            self.sync()

    def poll(self):
        if self.job is None:
            return
        request, stop, results = self.job
        try:
            raw, error = results.get_nowait()
        except Empty:
            return
        self.timer.stop()
        self.job = None
        if stop.is_set():
            self.status.setText("Request cancelled.")
        elif error is not None:
            self.status.setText(error)
        else:
            try:
                proposal = validate(request, raw)
                proposal.verify_current(self.window.document)
                self.proposal = proposal
                self.preview.setPlainText(
                    f"Attach to {request.entity_id}\n{proposal.summary}\n\n{proposal.diff}"
                )
                self.status.setText("Review the entire diff before applying.")
            except (OSError, ValueError, SyntaxError) as exc:
                self.status.setText(f"Proposal rejected: {exc}")
        self.sync()

    def apply(self):
        if not self.approve.isEnabled():
            return
        proposal, self.proposal = self.proposal, None
        try:
            if self.window.document.apply_assistant(proposal, self.window.projects.warn):
                self.status.setText("Applied. Edit → Undo restores the previous file and attachment.")
            else:
                self.status.setText("Apply failed. See Console.")
        except (OSError, ValueError) as exc:
            self.status.setText(f"Apply rejected: {exc}")
        self.sync()

    def close(self):
        self.cancel_request()
        self.timer.stop()
