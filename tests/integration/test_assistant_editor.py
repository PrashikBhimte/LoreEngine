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
