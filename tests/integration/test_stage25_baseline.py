"""Stage 25 measures real native and Qt paths without changing the engine."""

import json

from loreengine.assets.project import Project
from loreengine.gameplay.room import make_room
from tools.stage25_baseline import fixture, run


def test_runtime_baseline_renders_and_reports_real_scene_metrics(tmp_path):
    scene = fixture("dense")
    assert len(scene.entities()) == 225
    project = Project.create(tmp_path / "baseline", make_room())
    report = run(mode="runtime", frames=2, warmup=1, resolution=(320, 240), project_path=project.root)
    assert report["fixture"] == "project"
    assert report["project_open_ms"] >= 0
    assert report["entities"] == len(project.scene.entities())
    result = report["result"]
    assert result["scene_graph"]["geoms"] > 0
    assert result["scene_graph"]["vertices"] > 0
    assert result["frame_wall"]["p95_ms"] > 0
    assert result["working_set_bytes_after_frames"] > 0
    assert result["draw_calls"] is None and result["gpu_time_ms"] is None
    assert json.loads(json.dumps(report))["schema_version"] == 1


def test_editor_baseline_measures_live_viewport():
    report = run(scene_name="room", mode="editor", frames=2, warmup=1)
    result = report["result"]
    assert result["frame_render_readback_wall"]["p95_ms"] > 0
    assert result["request_to_frame_wall"]["p95_ms"] >= result["frame_render_readback_wall"]["mean_ms"]
    assert result["qt_heartbeat_lateness"] is not None
    assert result["graphics_device"]["renderer"]


def test_editor_baseline_continues_after_sample_history_wraps():
    report = run(scene_name="room", mode="editor", frames=121, warmup=1)
    assert report["frames"] == 121
    assert report["result"]["request_to_frame_wall"]["p95_ms"] > 0
