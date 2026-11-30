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


def _warm(provider, result):
    try:
        provider.warm()
    except Exception as exc:
        result.put(str(exc))
    else:
        result.put(None)


class Assistant(QObject):
    def __init__(self, window, provider=None):
        super().__init__(window)
        self.window = window
        self.provider = provider if provider is not None else Ollama()
        self.job = None
        self.proposal = None
        self.supports_warm = callable(getattr(self.provider, "warm", None))
        self.model_ready = not self.supports_warm
        self.warm_result = None
        self.warm_failed = False
        self.closed = False
        self.timer = QTimer(self, interval=35)
        self.timer.timeout.connect(self.poll)
        self.refresh_model = QTimer(self, singleShot=True, interval=45000)
        self.refresh_model.timeout.connect(self.warm_model)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        self.status = QLabel(f"Local Ollama | {MODEL}")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Describe the selected entity’s behavior")
        self.generate = QPushButton("Generate proposal")
        self.cancel = QPushButton("Cancel request")
        self.retry = QPushButton("Retry model load")
        self.retry.clicked.connect(self.warm_model)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.approve = QPushButton("Apply reviewed diff")
        for widget in (self.status, self.retry, self.prompt, self.generate, self.cancel, self.preview, self.approve):
            layout.addWidget(widget)
        self.generate.clicked.connect(self.request)
        self.cancel.clicked.connect(self.cancel_request)
        self.approve.clicked.connect(self.apply)
        dock = window._dock("Local Assistant", panel, Qt.DockWidgetArea.RightDockWidgetArea)
        window.tabifyDockWidget(window.findChild(type(dock), "Inspector"), dock)
        dock.hide()
        self.dock = dock
        dock.visibilityChanged.connect(self.dock_visibility)
        dock.toggleViewAction().toggled.connect(self.dock_toggled)
        window.view_menu.addAction(dock.toggleViewAction())
        self.sync()

    def dock_visibility(self, visible):
        if visible and not self.refresh_model.isActive():
            self.warm_model()

    def dock_toggled(self, opened):
        if self.supports_warm and not opened:
            self.refresh_model.stop()
            self.model_ready = False
            self.sync()

    def warm_model(self):
        if (self.closed or not self.supports_warm or not self.dock.toggleViewAction().isChecked()
                or self.warm_result is not None):
            return
        if self.job is not None:
            return  # The proposal already renews the model's keep-alive.
        if not self.model_ready:
            self.status.setText(f"Loading {MODEL} in Ollama…")
        self.warm_failed = False
        self.refresh_model.stop()
        self.warm_result = Queue()
        Thread(target=_warm, args=(self.provider, self.warm_result), daemon=True).start()
        self.timer.start()
        self.sync()

    def sync(self):
        document = self.window.document
        ready = document.project is not None and document.selection is not None and not self.window.viewport.playing
        available = self.model_ready and self.warm_result is None
        self.prompt.setEnabled(available)
        self.retry.setVisible(self.warm_failed)
        self.generate.setEnabled(ready and available and self.job is None)
        self.cancel.setEnabled(self.job is not None and not self.job[1].is_set())
        self.approve.setEnabled(ready and available and self.proposal is not None and self.job is None)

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
        self.refresh_model.stop()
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
        if self.warm_result is not None:
            try:
                error = self.warm_result.get_nowait()
            except Empty:
                return
            self.warm_result = None
            self.timer.stop()
            if self.dock.toggleViewAction().isChecked():
                was_ready = self.model_ready
                self.model_ready = error is None
                self.warm_failed = error is not None
                if error is not None:
                    self.status.setText(f"Model load failed. {error}")
                else:
                    if not was_ready:
                        self.status.setText(f"{MODEL} ready.")
                    self.refresh_model.start()
            self.sync()
            return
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
            if self.supports_warm:
                self.model_ready = False
                self.warm_failed = True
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
        if self.supports_warm and self.dock.toggleViewAction().isChecked() and self.model_ready:
            self.refresh_model.start()
        elif self.supports_warm and self.dock.toggleViewAction().isChecked() and not self.warm_failed:
            self.warm_model()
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
        self.closed = True
        self.cancel_request()
        self.timer.stop()
        self.refresh_model.stop()
