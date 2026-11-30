"""Controlled provider and transaction tests. No simulated response is a live inference result."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from threading import Event, Thread

import pytest
from PySide6.QtWidgets import QApplication

from loreengine.assets.project import Project
from loreengine.editor.document import EditorDocument
from loreengine.gameplay.room import DOOR, make_room
from loreengine.intelligence.ollama import MODEL, Ollama
from loreengine.intelligence.proposal import capture, validate
from loreengine.runtime.components import ScriptBinding


SOURCE = """from loreengine.sdk import Behaviour

class Script(Behaviour):
    def on_interact(self, context):
        if context.has_item("brass"):
            context.open_door()
        else:
            context.notify("Locked. Find the brass key.")
"""


@pytest.fixture
def document(tmp_path):
    app = QApplication.instance() or QApplication([])
    document = EditorDocument(make_room())
    document.open_project(Project.create(tmp_path / "room", document.scene))
    document.select(DOOR)
    yield document


def response(request, **changes):
    fields = {"entity_id": str(request.entity_id), "path": request.path, "summary": "Require key", "script": SOURCE}
    return json.dumps(fields | changes)


def test_rejects_wrong_entity_path_code_and_stale_proposal(document):
    request = capture(document, "Require the brass key")
    for payload in (response(request, entity_id="other"), response(request, path="../outside.py"),
                    response(request, command="shell"), response(request, script="print('no class')"),
                    response(request, script="import os\n" + SOURCE)):
        with pytest.raises(ValueError):
            validate(request, payload)
    with pytest.raises(SyntaxError):
        validate(request, response(request, script="class Script("))
    proposal = validate(request, response(request))
    document.select(None)
    with pytest.raises(ValueError, match="changed"):
        proposal.verify_current(document)


def test_apply_undo_redo_and_external_edit_conflict(document):
    request = capture(document, "Require the brass key")
    proposal = validate(request, response(request))
    assert "+class Script" in proposal.diff
    path = document.project.resolve(request.path)
    reports = []
    assert not path.exists()
    assert document.apply_assistant(proposal, reports.append)
    assert path.read_bytes() == SOURCE.encode()
    assert document.scene.component(DOOR, ScriptBinding).path == request.path
    document.history.undo()
    assert not path.exists()
    with pytest.raises(KeyError):
        document.scene.component(DOOR, ScriptBinding)
    document.history.redo()
    path.write_text("# user edit", encoding="utf-8")
    document.history.undo()
    assert path.read_text() == "# user edit"
    assert document.scene.component(DOOR, ScriptBinding).path == request.path
    assert "outside this transaction" in reports[-1]


def test_transaction_rolls_back_file_if_scene_application_fails(document, monkeypatch):
    request = capture(document, "Require the brass key")
    proposal = validate(request, response(request))
    reports = []

    def fail(*_):
        raise RuntimeError("interrupted scene application")

    monkeypatch.setattr(document, "_apply_scene", fail)
    assert not document.apply_assistant(proposal, reports.append)
    assert not document.project.resolve(request.path).exists()
    with pytest.raises(KeyError):
        document.scene.component(DOOR, ScriptBinding)
    assert "interrupted scene application" in reports[-1]


def test_ollama_protocol_against_simulated_http_server(document):
    request = capture(document, "Require the brass key")
    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.update(path=self.path, body=json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps({"done": True, "message": {"content": response(request)}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            provider = Ollama(port=server.server_port, timeout=3)
            try:
                provider.warm()
                assert seen["path"] == "/api/generate"
                assert seen["body"]["keep_alive"] == "2m"
                assert "prompt" not in seen["body"]
                context_size = seen["body"]["options"]["num_ctx"]
                raw = provider.propose(request.messages, request.schema, Event())
            except ValueError as exc:
                if isinstance(exc.__cause__, PermissionError):
                    pytest.skip("Windows sandbox denied the loopback connection")
                raise
            assert validate(request, raw).script == SOURCE
            assert seen["path"] == "/api/chat"
            assert seen["body"]["model"] == MODEL
            assert seen["body"]["format"] == request.schema
            assert seen["body"]["keep_alive"] == "2m"
            assert seen["body"]["options"]["num_ctx"] == context_size
        finally:
            server.shutdown()
            worker.join()


def test_recovers_double_escaped_script_before_review(document):
    request = capture(document, "Require the brass key")
    assert validate(request, response(request, script=SOURCE.replace("\n", r"\n"))).script == SOURCE


def test_real_local_ollama_proposal(document):
    if os.environ.get("LOREENGINE_TEST_OLLAMA") != "1":
        pytest.skip("set LOREENGINE_TEST_OLLAMA=1 to run real local inference")
    request = capture(document, "Require the brass key before opening the exit door. Show Locked if the key is missing.")
    provider = Ollama()
    provider.warm()
    proposal = validate(request, provider.propose(request.messages, request.schema, Event()))
    assert "on_interact" in proposal.script
    assert "has_item" in proposal.script
