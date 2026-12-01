"""Verify catalog opening and removal with real editor settings."""

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QListWidget, QPushButton

from loreengine.editor.window import EditorWindow


def test_catalog_opens_project_and_removal_releases_name(tmp_path):
    app = QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path / "catalog.ini"), QSettings.Format.IniFormat)
    window = EditorWindow(settings=settings)
    try:
        controls = window.projects
        project = controls.create_named(tmp_path / "open", "Catalog Trial")
        old = controls.create_named(tmp_path / "old", "Old Trial")

        def open_from_catalog():
            dialog = app.activeModalWidget()
            if not isinstance(dialog, QDialog):
                return
            project_list = dialog.findChild(QListWidget)
            if project_list and project_list.count() == 2:
                project_list.setCurrentRow(0)
                next(button for button in dialog.findChildren(QPushButton) if button.text() == "Open Project").click()
            else:
                dialog.reject()

        QTimer.singleShot(0, open_from_catalog)
        controls.catalog_action.trigger()
        assert controls.project.project_id == project.project_id
        with controls.catalog.edit():
            key = str(old.project_id)
            controls.catalog.remove(key, controls.catalog.entries[key])
        assert (old.root / "project.json").is_file()
        replacement = controls.create_named(tmp_path / "replacement", "Old Trial")
        assert replacement.project_id != old.project_id
        with controls.catalog.edit():
            key = str(replacement.project_id)
            controls.catalog.remove(key, controls.catalog.entries[key], recycle=True)
        assert not replacement.root.exists()
        with controls.catalog.edit():
            assert key not in controls.catalog.entries
    finally:
        window.close()
        app.processEvents()
