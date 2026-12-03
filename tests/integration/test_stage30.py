import json

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QPushButton

from loreengine.assets.project import Project
from loreengine.editor import asset_assistant
from loreengine.editor.window import EditorWindow
from loreengine.gameplay.room import make_room
from loreengine.intelligence.asset_proposal import parse_prop
from loreengine.runtime.components import LodModels, ModelAsset, StaticCollision


PROP = {"name": "Crate", "parts": [{"center": [0, 0, 0.5], "size": [1, 1, 1], "color": [0.5, 0.3, 0.2]}]}


def test_prop_payload_rejects_unexpected_fields():
    with pytest.raises(ValueError, match="require center"):
        parse_prop(json.dumps({"name": "Crate", "parts": [dict(PROP["parts"][0], code="unexpected")]}))


def test_prop_payload_rejects_disconnected_parts():
    with pytest.raises(ValueError, match="disconnected"):
        parse_prop(json.dumps({"name": "Crate", "parts": [*PROP["parts"],
                                                        dict(PROP["parts"][0], center=[0, 0, 5])]}))


def test_review_and_place_generated_prop(tmp_path, monkeypatch):
    class Provider:
        def propose(self, messages, schema, cancelled):
            return json.dumps(PROP)

    monkeypatch.setattr(asset_assistant, "Ollama", Provider)
    app = QApplication.instance() or QApplication([])
    project = Project.create(tmp_path / "project", make_room())
    window = EditorWindow()
    window.projects.set_project(project)
    reviewed = []
    timer = QTimer(interval=50)
    deadline = QTimer(singleShot=True, interval=10000)
    deadline.timeout.connect(lambda: app.activeModalWidget().reject() if app.activeModalWidget() else None)

    def review():
        dialog = app.activeModalWidget()
        if not isinstance(dialog, QDialog):
            return
        buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
        if buttons["Add prefab to project"].isEnabled():
            reviewed.append(not project.assets)
            buttons["Add prefab to project"].click()
        elif buttons["Generate draft"].isEnabled() and not dialog.findChild(QLineEdit).text():
            dialog.findChild(QLineEdit).setText("A wooden crate")
            buttons["Generate draft"].click()

    timer.timeout.connect(review)
    try:
        assert window.projects.asset_assistant_action in window.view_menu.actions()
        timer.start()
        deadline.start()
        window.projects.asset_assistant_action.trigger()
        assert reviewed == [True]
        record = next(record for record in project.assets.values() if record.kind == "prefab")
        window.document.place_asset(record.id)
        entity = window.document.selection
        assert window.document.scene.component(entity, StaticCollision).size == pytest.approx((1.12, 1.12, 1))
        primary = window.document.scene.component(entity, ModelAsset).asset_id
        lower = window.document.scene.component(entity, LodModels).asset_ids[0]
        assert project.model_report(primary).triangles == 60
        assert project.model_report(lower).triangles == 12
        assert project.model_report(primary).texture_pixels == 128 * 128
    finally:
        timer.stop()
        deadline.stop()
        window.document.history.setClean()
        window.projects.asset_dirty = False
        window.close()
