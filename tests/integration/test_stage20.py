"""Responsive layout authoring and native widget verification."""

from dataclasses import replace
import os
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

from direct.showbase.MessengerGlobal import messenger
from panda3d.core import PNMImage, WindowProperties
from PySide6.QtWidgets import QApplication
import pytest

from loreengine.assets.presentation import Presentation
from loreengine.assets.screen_layout import ScreenLayout, Widget, WidgetStyle, read_font
from loreengine.editor.presentation import PresentationDialog
from loreengine.editor.screen_layout import starter
from loreengine.gameplay.menu import NativeMenu
from loreengine.runtime.backend import Runtime
from tools.stage10_demo import create


def widget(kind, text, y, **fields):
    return Widget(uuid4(), kind, text, 0.05, y, 0.42, 0.11, 0.022, **fields)


def test_stage20_canvas_resolves_nested_layout_at_multiple_aspects(tmp_path):
    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "project")
    menu = starter("menu")
    panel = Widget(uuid4(), "container", "Tools", 0.50, 0.06, 0.48, 0.85, 0.02, flow="column", padding=0.1)
    slider = widget("slider", "Music", 0.1, parent=panel.id, style="Accent", anchor="right")
    progress = widget("progress", "Level", 0.2, parent=panel.id)
    style = WidgetStyle((1, 1, 1, 1), (0.15, 0.2, 0.35, 1), (0.8, 0.5, 0.1, 1), 0.025)
    menu = replace(menu, widgets=(*menu.widgets, panel, slider, progress), styles=(("Accent", style),), responsive=True)
    view = PresentationDialog(None, project, Presentation(menu_layout=menu))
    try:
        editor = view.layouts["menu"]
        editor.aspect.setCurrentIndex(1)
        narrow = editor.items[-2].rect().width()
        editor.aspect.setCurrentIndex(3)
        assert editor.items[-2].rect().width() == pytest.approx(narrow)
        assert editor.value() == menu
        resolved = {item.id: (item, rect) for item, rect in menu.resolve(16 / 9)}
        assert resolved[slider.id][0].focus == style.focus
        assert resolved[slider.id][1][1] < resolved[progress.id][1][1]
        with pytest.raises(ValueError, match="acyclic"):
            replace(menu, widgets=(*menu.widgets[:-3], replace(panel, parent=panel.id), slider, progress))
        view.apply()
        view.value.write(project)
        assert Presentation.read(project).menu_layout == menu
    finally:
        view.close()
        app.processEvents()


def test_stage20_native_widgets_keep_live_values_and_focus_on_resize():
    image_id = uuid4()
    items = (
        widget("slider", "Slider", 0.05, channel="level", value=0.3),
        widget("dropdown", "", 0.17, options=("Small", "Large"), channel="size"),
        widget("toggle", "Toggle", 0.29, channel="toggle"),
        widget("key_capture", "Key", 0.41, channel="key"),
        widget("list", "", 0.53, options=tuple(f"Row {index}" for index in range(20))),
        widget("progress", "Level", 0.65, channel="level"),
        widget("image", "", 0.77, image=image_id),
        widget("scroll", "\n".join(f"Line {index}" for index in range(20)), 0.89),
    )
    layout = ScreenLayout(items, responsive=True)
    image = PNMImage(16, 8)
    image.fill(0.2, 0.7, 0.3)
    with Runtime(None, camera_controls=False, sync_video=False, window_size=(960, 640)) as runtime:
        ui = NativeMenu(runtime)
        def wait(condition):
            deadline = monotonic() + 4
            while not condition() and monotonic() < deadline:
                runtime._base.taskMgr.step()
                sleep(0.005)
            assert condition()
        try:
            fonts = (read_font(Path(os.environ["SystemRoot"]) / "Fonts/segoeui.ttf"),) if os.name == "nt" else ()
            ui.show("", "", [], layout=layout, fonts=fonts, images={image_id: image})
            messenger.send("arrow_right")
            wait(lambda: ui.widgets.values["level"] > 0.34)
            assert ui.widgets.values["level"] == pytest.approx(0.35)
            messenger.send("tab")
            messenger.send("arrow_right")
            assert ui.buttons[1].get() == "Large"
            messenger.send("tab")
            messenger.send("enter")
            assert ui.widgets.values["toggle"] == 1
            messenger.send("tab")
            messenger.send("enter")
            messenger.send("r")
            assert ui.widgets.values["key"] == "r"
            messenger.send("tab")
            messenger.send("page_down")
            assert ui.widgets.scrollbars[4].getValue() > 0
            properties = WindowProperties()
            properties.setSize(690, 600)
            runtime.window.requestProperties(properties)
            wait(lambda: ui.aspect == pytest.approx(690 / 600))
            assert ui.focus == 4
            assert ui.widgets.values["level"] == pytest.approx(0.35)
            assert ui.buttons[1].get() == "Large"
            assert ui.widgets.scrollbars[4].getValue() > 0
        finally:
            ui.destroy()
