"""Qt integration with a scripted provider double, separate from local inference."""

import json
from threading import Event
from time import monotonic

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from loreengine.assets.project import Project
from loreengine.editor.window import EditorWindow
from loreengine.gameplay.room import DOOR, make_room
from loreengine.runtime.components import ScriptBinding


class SimulatedProvider:
    def __init__(self):
        self.release = Event()

    def propose(self, messages, schema, cancelled):
        self.release.wait(4)
        fields = json.loads(messages[1]["content"])
        return json.dumps({
            "entity_id": fields["entity_id"], "path": fields["path"], "summary": "Simulated proposal",
            "script": "from loreengine.sdk import Behaviour\nclass Script(Behaviour):\n    pass\n",
        })


def test_review_apply_and_cancel_keep_editor_responsive(tmp_path):
    app = QApplication.instance() or QApplication([])
    provider = SimulatedProvider()
    window = EditorWindow(assistant_provider=provider)
    window.show()
    try:
        project = Project.create(tmp_path / "room", make_room())
        window.projects.set_project(project)
        document = window.document
        document.select(DOOR)
        assistant = window.assistant
        assistant.prompt.setText("Require the key")
        assistant.generate.click()
        assert assistant.job is not None
        window.resize(950, 730)
        app.processEvents()
        assert window.width() == 950
        assert not (project.root / "scripts").exists()
        assistant.cancel.click()
        provider.release.set()
        end = monotonic() + 4
        while assistant.job is not None and monotonic() < end:
            QTest.qWait(25)
        assert assistant.proposal is None
        assert "cancelled" in assistant.status.text().lower()
        assistant.generate.click()
        end = monotonic() + 4
        while assistant.job is not None and monotonic() < end:
            QTest.qWait(25)
        assert "Simulated proposal" in assistant.preview.toPlainText()
        assert not (project.root / "scripts").exists()
        assistant.approve.click()
        binding = document.scene.component(DOOR, ScriptBinding)
        assert project.resolve(binding.path).is_file()
        assert window.projects.save_current()
        assert window.room_action.isEnabled()
    finally:
        window.projects.asset_dirty = False
        window.document.history.setClean()
        window.close()
        app.processEvents()

class WarmProvider(SimulatedProvider):
    def __init__(self):
        super().__init__()
        self.loading = Event()
        self.finish_loading = Event()
        self.fail = True

    def warm(self):
        self.loading.set()
        self.finish_loading.wait(5)
        if self.fail:
            raise ValueError("Ollama unavailable")


def test_dock_warms_model_before_enabling_proposals_and_retries(tmp_path):
    app = QApplication.instance() or QApplication([])
    provider = WarmProvider()
    window = EditorWindow(assistant_provider=provider)
    assistant = window.assistant
    window.show()
    try:
        window.projects.set_project(Project.create(tmp_path / "room", make_room()))
        window.document.select(DOOR)
        assert not provider.loading.is_set()
        assert not assistant.generate.isEnabled()
        assistant.dock.show()
        assistant.dock.raise_()
        for _ in range(100):
            if provider.loading.is_set():
                break
            QTest.qWait(20)
        assert provider.loading.is_set()
        assert "Loading" in assistant.status.text()
        assert not assistant.prompt.isEnabled() and not assistant.generate.isEnabled()
        provider.finish_loading.set()
        for _ in range(100):
            if assistant.warm_failed:
                break
            QTest.qWait(20)
        assert "Ollama unavailable" in assistant.status.text()
        assert assistant.retry.isVisible() and not assistant.generate.isEnabled()
        provider.fail = False
        assistant.retry.click()
        for _ in range(100):
            if assistant.model_ready:
                break
            QTest.qWait(20)
        assert assistant.generate.isEnabled()
        assert assistant.refresh_model.isActive()
        provider.loading.clear()
        assistant.refresh_model.timeout.emit()
        for _ in range(100):
            if provider.loading.is_set() and assistant.warm_result is None:
                break
            QTest.qWait(20)
        assert provider.loading.is_set() and assistant.refresh_model.isActive()
        assistant.dock.close()
        app.processEvents()
        assert not assistant.refresh_model.isActive()
        assert not assistant.generate.isEnabled()
    finally:
        provider.finish_loading.set()
        window.close()
        app.processEvents()
