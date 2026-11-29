import json
from pathlib import Path

import pytest
from PySide6.QtCore import QProcess, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from loreengine.assets.project import Project, read_json
from loreengine.editor.window import EditorWindow
from loreengine.gameplay.room import KEY, NOTE, ROOM_LIGHT, make_room
from loreengine.gameplay.session import RoomSession
from loreengine.gameplay.story_mode import SCENES, StoryWindow
from loreengine.narrative.cinematic import Track
from loreengine.narrative.storage import StorySlot
from loreengine.narrative.story import Graph, Story
from loreengine.runtime.backend import FIXED_STEP, Runtime
from loreengine.runtime.components import Atmosphere

from test_gameplay import advance, aim_at, walk_to


STORY = Path(__file__).resolve().parents[2] / "examples/narrative/room_story.json"
SHOT = {
    "duration": 1,
    "frames": [{"time": 0, "position": [0, -3, 2], "hpr": [170, 0, 0]},
               {"time": 1, "position": [2, -3, 2], "hpr": [-170, 0, 0]}],
    "cues": [{"start": 0, "end": 0.7, "text": "Opening shot"}],
}


def test_track_interpolation_and_invalid_timing():
    track = Track.parse(SHOT)
    assert track.sample(0.5) == ((1, -3, 2), (180, 0, 0), "Opening shot")
    assert track.sample(0.7)[2] == ""
    with pytest.raises(ValueError, match="strictly increasing"):
        Track.parse({**SHOT, "frames": [SHOT["frames"][0]] * 2})
    with pytest.raises(ValueError, match="cannot overlap"):
        Track.parse({**SHOT, "cues": SHOT["cues"] * 2})


def test_project_story_editor_round_trip(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    project = Project.create(tmp_path / "room", make_room())
    data = read_json(STORY)
    data["nodes"]["find_key"]["events"]["key_collected"] = "missing"
    project.resolve("story.json").write_text(json.dumps(data), encoding="utf-8")
    try:
        window.projects.set_project(project)
        panel = window.story
        assert panel.graph is None and not window.story_action.isEnabled()
        assert "missing target 'missing'" in panel.findings.item(0).text()
        assert any(item.pen().color().name() == "#ef5252" for item in panel.view.scene().items()
                   if hasattr(item, "pen"))
        panel.reveal(panel.findings.item(0))
        assert panel.node_id == "find_key"
        panel.arm()
        dest = panel.cards["unlock"]
        panel.view.centerOn(dest)
        QTest.mouseClick(panel.view.viewport(), Qt.MouseButton.LeftButton,
                         pos=panel.view.mapFromScene(dest.sceneBoundingRect().center()))
        assert panel.graph is not None and window.story_action.isEnabled()

        panel.pick("arrival")
        panel.arm()
        panel.pick("quiet_exit")
        assert any("unreachable node: response" == panel.findings.item(index).text()
                   for index in range(panel.findings.count()))
        window.document.history.undo()
        panel.pick("response")
        panel.subtitle.setText("Dispatch revised")
        panel.choice.setCurrentText("report")
        panel.label.setText("File a report")
        panel.requires.setCurrentText("")
        panel.apply_dialogue()
        panel.objective_text.setText("Pick a response")
        panel.apply_objectives()
        assert panel.graph.objectives["decision"] == "Pick a response"
        assert panel.node()["choices"]["report"] == {"label": "File a report", "next": "filed_report"}
        window.document.history.undo()
        assert panel.graph.objectives["decision"] != "Pick a response"
        window.document.history.redo()

        search = window.scene_tools
        search.query.setText("boxmesh")
        assert search.matches.count() > 0
        search.query.setText("brass key")
        assert search.matches.count() == 1
        search.matches.setCurrentRow(0)
        assert window.document.selection == KEY
        search.query.setText("atmosphere")
        assert search.matches.count() == 0
        def room_light():
            path = window.viewport.preview.runtime.entity_node(ROOM_LIGHT).find("**/+PointLight")
            return tuple(path.node().getColor())

        before = room_light()
        search.preset.setCurrentText("Cool mist")
        search.apply()
        assert search.matches.count() == 1
        assert window.viewport.preview.runtime.scene_root.hasFog()
        assert room_light() == pytest.approx(tuple(channel * 0.83 for channel in before[:3]) + (before[3],))
        window.document.history.undo()
        assert search.matches.count() == 0
        assert not window.viewport.preview.runtime.scene_root.hasFog()
        assert room_light() == pytest.approx(before)
        window.document.history.redo()
        window.viewport.render()
        assert window.viewport.render_stats()[2] > 0

        sequence = panel.sequencer
        sequence.name.setText("Arrival shot")
        sequence.add()
        panel.parentWidget().show()
        panel.setCurrentWidget(sequence)
        window.show()
        app.processEvents()
        assert not sequence.scrub.grab().isNull()
        original_camera = window.viewport.preview.camera.getTransform()
        sequence.scrub.setValue(1000)
        assert sequence.caption.text().endswith("Arrival")
        assert window.viewport.preview.camera.getTransform() != original_camera
        sequence.stop()
        assert window.viewport.preview.camera.getTransform().compareTo(original_camera) == 0
        sequence.cues.item(0, 2).setText("A revised cue")
        sequence.apply()
        assert panel.graph.sequences["Arrival shot"].cues[0][2] == "A revised cue"
        window.document.history.undo()
        assert panel.graph.sequences["Arrival shot"].cues[0][2] == "Arrival"
        window.document.history.redo()
        sequence.assign()
        assert panel.node()["sequence"] == "Arrival shot"

        assert window.projects.save_current()
        window.projects.set_project(Project.open(project.root))
        assert panel.graph.nodes["response"]["subtitle"] == "Dispatch revised"
        assert panel.graph.nodes["response"]["sequence"] == "Arrival shot"
        assert panel.graph.objectives["decision"] == "Pick a response"
        assert any(isinstance(part, Atmosphere) for entity in window.document.scene.entities()
                   for part in window.document.scene.components(entity.id))
    finally:
        window.document.history.setClean()
        window.close()
        app.processEvents()


def test_native_story_sequence_and_live_updates(tmp_path, capsys):
    data = read_json(STORY)
    data["sequences"] = {"intro": SHOT}
    data["nodes"]["find_key"]["sequence"] = "intro"
    graph = Graph(data, SCENES)
    with Runtime(make_room(), camera_controls=False, sync_video=False) as runtime:
        room = RoomSession(runtime)
        hud = StoryWindow(room, Story(graph), StorySlot(tmp_path, graph), debug=True)
        try:
            hud._foreground = True
            hud.update(0.5)
            assert hud.blocked() and hud.subtitle.getText() == "Opening shot"
            assert tuple(runtime.view_camera.getPos(runtime.scene_root)) == pytest.approx((1, -3, 2))
            hud.update(0.5)
            assert not hud.blocked()
            assert tuple(runtime.view_camera.getPos()) == pytest.approx((0, 0, 0))
            advance(room, 1)
            walk_to(room, 2.55, -0.9)
            aim_at(room, NOTE)
            room.interact()
            assert room.note_open
            room.escape()
            walk_to(room, 0, -2.2)
            walk_to(room, -2.8, -2.2)
            aim_at(room, KEY)
            room.interact()
            hud._next_debug = 0
            hud.update(FIXED_STEP)
            states = [json.loads(line.removeprefix("LORE_STORY ")) for line in capsys.readouterr().out.splitlines()
                      if line.startswith("LORE_STORY ")]
            assert states[0]["sequence"] == "intro"
            assert states[-1]["flags"]["read_note"] is True and states[-1]["objective"] == "door"
        finally:
            hud.close()
            room.close()


def test_editor_receives_native_story_process_output(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    try:
        project = Project.create(tmp_path / "room", make_room())
        project.resolve("story.json").write_bytes(STORY.read_bytes())
        window.projects.set_project(project)
        window.story_action.trigger()
        assert window.room_process.waitForStarted(5000), window.room_process.errorString()
        for _ in range(100):
            if window.story.debug.toPlainText() or window.room_process.state() == QProcess.ProcessState.NotRunning:
                break
            QTest.qWait(100)
        snapshot = window.story.debug.toPlainText()
        assert snapshot, window.console.toPlainText()
        state = json.loads(snapshot)
        assert state["chapter"] == "maintenance" and state["node"] == "find_key"
        assert state["flags"] == {"read_note": False}
    finally:
        window.room_process.terminate()
        if not window.room_process.waitForFinished(4000):
            window.room_process.kill()
            window.room_process.waitForFinished(4000)
        window.close()
        app.processEvents()
