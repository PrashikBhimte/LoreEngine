"""Editor palettes, toolbar marks and application branding."""

from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication


BRAND_DIRECTORY = Path(__file__).with_name("branding")
REPOSITORY = Path(__file__).resolve().parents[2]
THEMES = {
    "LoreEngine Dark": {
        "Window": "#1c1c1c", "WindowText": "#e6e6e6", "Base": "#151515",
        "AlternateBase": "#202020", "Text": "#e6e6e6", "Button": "#2b2b2b",
        "ButtonText": "#e6e6e6", "Highlight": "#4b4b4b", "HighlightedText": "#f1f1f1",
        "ToolTipBase": "#292929", "ToolTipText": "#e6e6e6", "Link": "#88efd1",
        "PlaceholderText": "#a6a6a6", "Mid": "#484848",
    },
    "LoreEngine Light": {
        "Window": "#eaf0f6", "WindowText": "#1b2b3c", "Base": "#ffffff",
        "AlternateBase": "#eff5fa", "Text": "#172a3d", "Button": "#dce7f1",
        "ButtonText": "#172a3d", "Highlight": "#006853", "HighlightedText": "#ffffff",
        "ToolTipBase": "#eaf0f6", "ToolTipText": "#172a3d", "Link": "#006853",
        "PlaceholderText": "#52667c", "Mid": "#879db3",
    },
}
GLYPHS = {
    "Create Cube": "M10 2 L17 6 L17 14 L10 18 L3 14 L3 6 Z M3 6 L10 10 L17 6 M10 10 L10 18",
    "Duplicate": "M6 6 L16 6 L16 16 L6 16 Z M3 12 L3 3 L12 3",
    "Delete": "M4 5 L16 5 M7 5 L7 3 L13 3 L13 5 M6 5 L6 17 L14 17 L14 5 M9 8 L9 14 M11 8 L11 14",
    "Undo": "M8 4 L3 9 L8 14 M3 9 L13 9 Q17 9 17 15",
    "Redo": "M12 4 L17 9 L12 14 M17 9 L7 9 Q3 9 3 15",
    "Move": "M2 10 L18 10 M10 2 L10 18 M5 7 L2 10 L5 13 M15 7 L18 10 L15 13 M7 5 L10 2 L13 5 M7 15 L10 18 L13 15",
    "Rotate": "M16 8 Q14 2 8 4 Q2 6 4 12 Q6 18 12 16 Q15 15 16 13 M12 8 L16 9 L17 5",
    "Scale": "M3 11 L3 17 L9 17 M11 3 L17 3 L17 9 M3 17 L17 3",
    "Play": "M6 3 L17 10 L6 17 Z",
    "Pause": "M7 4 L7 16 M13 4 L13 16",
    "Stop": "M4 4 L16 4 L16 16 L4 16 Z",
}


def brand_icon():
    return QIcon(str(BRAND_DIRECTORY / "LoreEngine.ico"))


def editor_palette(theme):
    palette = QApplication.style().standardPalette()
    for role, color in THEMES[theme].items():
        palette.setColor(QPalette.ColorRole[role], QColor(color))
    button = palette.color(QPalette.ColorRole.Button)
    palette.setColor(QPalette.ColorRole.Light, button.lighter(135))
    palette.setColor(QPalette.ColorRole.Midlight, button.lighter(115))
    palette.setColor(QPalette.ColorRole.Dark, button.darker(150))
    palette.setColor(QPalette.ColorRole.Shadow, button.darker(200))
    disabled = QColor("#919191" if theme == "LoreEngine Dark" else "#607288")
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)
    return palette


def toolbar_icon(glyph, palette):
    # Qt's SVG renderer keeps the same mark sharp at standard and high DPI.
    icon = QIcon()
    for mode, group in ((QIcon.Mode.Normal, QPalette.ColorGroup.Active),
                        (QIcon.Mode.Disabled, QPalette.ColorGroup.Disabled)):
        color = palette.color(group, QPalette.ColorRole.ButtonText).name()
        svg = QByteArray(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">'
            f'<path d="{GLYPHS[glyph]}" fill="none" stroke="{color}" stroke-width="1.65" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>'.encode("ascii")
        )
        renderer = QSvgRenderer(svg)
        for scale in (1, 2, 3):
            pixmap = QPixmap(QSize(20, 20) * scale)
            pixmap.fill(Qt.GlobalColor.transparent)
            with QPainter(pixmap) as painter:
                renderer.render(painter)
            pixmap.setDevicePixelRatio(scale)
            icon.addPixmap(pixmap, mode)
    return icon
