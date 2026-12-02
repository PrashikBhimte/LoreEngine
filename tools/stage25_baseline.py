"""Repeatable native and editor performance baseline; no gameplay changes."""

import argparse
import ctypes
import json
import platform
from math import ceil
from pathlib import Path
from statistics import mean
from time import perf_counter, sleep

from panda3d.core import SceneGraphAnalyzer, loadPrcFileData, unloadPrcFile

from loreengine.gameplay.room import make_room
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import BoxMesh
from loreengine.runtime.scene import Transform


def fixture(name):
    if name not in ("room", "dense"):
        raise ValueError("unknown baseline fixture")
    scene = make_room()
    if name == "dense":
        # Repeated authored props expose per-object scene and render overhead.
        for row in range(10):
            for column in range(20):
                entity = scene.create(f"Prop {row:02d}-{column:02d}")
                scene.set_transform(entity.id, Transform((column * 0.43 - 4.1, row * 0.75 - 2.2, 0.45)))
                scene.add_component(entity.id, BoxMesh((0.27, 0.25, 0.9), (0.35, 0.27, 0.2, 1)))
    return scene


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, ceil(len(ordered) * fraction) - 1)]


def distribution(values):
    if not values:
        raise ValueError("no performance samples")
    return {"mean_ms": round(mean(values) * 1000, 3),
            "p95_ms": round(percentile(values, 0.95) * 1000, 3),
            "max_ms": round(max(values) * 1000, 3)}


def working_set_bytes():
    if platform.system() != "Windows":
        return None
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("PageFaultCount", ctypes.c_uint32),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t)]
    current_process = ctypes.windll.kernel32.GetCurrentProcess
    current_process.restype = ctypes.c_void_p
    process = current_process()
    value = Counters()
    value.cb = ctypes.sizeof(value)
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32)
    query.restype = ctypes.c_int
    if not query(process, ctypes.byref(value), value.cb):
        raise OSError("GetProcessMemoryInfo failed")
    return value.WorkingSetSize


def hardware_info():
    info = {"platform": platform.platform(), "machine": platform.machine(),
            "processor": platform.processor(), "python": platform.python_version(),
            "system_ram_bytes": None}
    if platform.system() == "Windows":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            info["processor"] = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        class Memory(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
                        ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                        ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                        ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                        ("ullAvailExtendedVirtual", ctypes.c_uint64)]
        memory = Memory()
        memory.dwLength = ctypes.sizeof(memory)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            raise OSError("GlobalMemoryStatusEx failed")
        info["system_ram_bytes"] = memory.ullTotalPhys
    return info


def scene_counts(root):
    analyzer = SceneGraphAnalyzer()
    analyzer.add_node(root.node())
    return {"nodes": analyzer.get_num_nodes(), "geoms": analyzer.get_num_geoms(),
            "vertices": analyzer.get_num_vertices()}


def graphics_device(runtime):
    gsg = runtime.window.getGsg()
    return {"vendor": gsg.getDriverVendor(), "renderer": gsg.getDriverRenderer(),
            "driver_version": gsg.getDriverVersion()}


def runtime_run(scene, frames, warmup, display, resolution, project=None):
    started = perf_counter()
    with Runtime(None, window=display == "window", sync_video=False,
                 offscreen_size=resolution if display == "offscreen" else None,
                 window_size=resolution if display == "window" else None) as runtime:
        opened = perf_counter()
        for _ in runtime.build_scene(scene, project, strict_assets=project is not None):
            pass
        built = perf_counter()
        counts = scene_counts(runtime._root)
        samples, sim_samples = [], []
        initial_memory = working_set_bytes()
        for index in range(warmup + frames):
            frame_start = perf_counter()
            runtime.advance(1 / 60)
            simulated = perf_counter()
            runtime._base.graphicsEngine.renderFrame()
            ended = perf_counter()
            if index >= warmup:
                samples.append(ended - frame_start)
                sim_samples.append(simulated - frame_start)
        final_memory = working_set_bytes()
        device = graphics_device(runtime)
    return {"display": display, "resolution": list(resolution), "graphics_device": device,
            "startup_ms": round((opened - started) * 1000, 3),
            "scene_build_ms": round((built - opened) * 1000, 3),
            "frame_wall": distribution(samples), "simulation_cpu_wall": distribution(sim_samples),
            "working_set_bytes_before_frames": initial_memory,
            "working_set_bytes_after_frames": final_memory, "scene_graph": counts,
            "gpu_time_ms": None, "draw_calls": None}


def editor_run(scene, frames, warmup, project=None):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from loreengine.editor.document import EditorDocument
    from loreengine.editor.viewport import Viewport

    app = QApplication.instance() or QApplication([])
    started = perf_counter()
    document = EditorDocument(scene)
    document.project = project
    viewport = Viewport(document)
    viewport.show()
    app.processEvents()
    built = perf_counter()
    initial_memory = working_set_bytes()
    heartbeat = []
    previous = [perf_counter()]
    timer = QTimer(interval=10)
    def beat():
        now = perf_counter()
        heartbeat.append(max(0.0, now - previous[0] - 0.01))
        previous[0] = now
    timer.timeout.connect(beat)
    timer.start()
    samples = []
    try:
        for index in range(warmup + frames):
            viewport.yaw += 0.5
            before = viewport._render_samples[-1][0]
            request_time = perf_counter()
            viewport.update_camera()
            deadline = request_time + 5
            while viewport._render_samples[-1][0] <= before:
                app.processEvents()
                if perf_counter() > deadline:
                    raise TimeoutError("editor viewport did not render")
                sleep(0.001)
            if index >= warmup:
                samples.append(perf_counter() - request_time)
    finally:
        timer.stop()
        final_memory = working_set_bytes()
        device = graphics_device(viewport.preview.runtime)
        viewport.close_preview()
        viewport.close()
        app.processEvents()
    return {"viewport_size": [800, 600], "viewport_startup_ms": round((built - started) * 1000, 3),
            "graphics_device": device,
            "working_set_bytes_before_frames": initial_memory,
            "working_set_bytes_after_frames": final_memory,
            "request_to_frame_wall": distribution(samples),
            "qt_heartbeat_lateness": distribution(heartbeat) if heartbeat else None,
            "frame_render_readback_wall": distribution([cost for _, cost in list(viewport._render_samples)[-frames:]]),
            "gpu_time_ms": None, "draw_calls": None}


def run(scene_name="room", mode="runtime", frames=120, warmup=30,
        display="offscreen", resolution=(1280, 720), project_path=None, pstats=False):
    if frames < 1 or warmup < 0 or min(resolution) < 1:
        raise ValueError("frames and resolution must be positive; warmup must be nonnegative")
    project = None
    project_open_ms = None
    if project_path is None:
        scene = fixture(scene_name)
    else:
        from loreengine.assets.project import Project
        started = perf_counter()
        project = Project.open(project_path)
        project_open_ms = round((perf_counter() - started) * 1000, 3)
        scene = project.scenes[project.startup_scene_id].scene
    config = loadPrcFileData("Stage 25 PStats", "want-pstats 1\npstats-gpu-timing 1") if pstats else None
    try:
        result = (runtime_run(scene, frames, warmup, display, resolution, project)
                  if mode == "runtime" else editor_run(scene, frames, warmup, project))
    finally:
        if config is not None:
            unloadPrcFile(config)
    return {"schema_version": 1, "fixture": "project" if project is not None else scene_name,
            "project_path": str(Path(project_path).resolve()) if project is not None else None,
            "project_open_ms": project_open_ms, "mode": mode, "pstats_enabled": pstats,
            "entities": len(scene.entities()), "frames": frames, "warmup_frames": warmup,
            "hardware": hardware_info(),
            "interpretation": "wall timings include API submission and may include GPU waits; GPU time needs a separate PStats capture, and actual draw calls need an instrumented graphics profiler",
            "result": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", choices=("room", "dense"), default="room")
    parser.add_argument("--mode", choices=("runtime", "editor"), default="runtime")
    parser.add_argument("--project", type=Path, help="saved project to measure instead of a generated fixture")
    parser.add_argument("--display", choices=("offscreen", "window"), default="offscreen")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--frames", type=int, default=120)
    parser.add_argument("--warmup", type=int, default=30)
    parser.add_argument("--pstats", action="store_true", help="connect to a separately running Panda3D PStats server with GPU timing")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.scene, args.mode, args.frames, args.warmup,
                 args.display, (args.width, args.height), args.project, args.pstats)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
