import sys

from panda3d.core import GraphicsBuffer
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from probe import open_scene


class Viewport(QWidget):
    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.frame = QImage()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.palette().window())
        if not self.frame.isNull():
            size = self.frame.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRect(0, 0, size.width(), size.height())
            target.moveCenter(self.rect().center())
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(target, self.frame)
        painter.end()


class Host(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LoreEngine Stage 00 — Qt offscreen viewport")
        self.resize(640, 500)
        self.viewport = Viewport()
        self.editor = QLineEdit()
        self.editor.setPlaceholderText("Click here and type, or click the viewport and press Space")
        layout = QVBoxLayout(self)
        layout.addWidget(self.viewport, 1)
        layout.addWidget(self.editor)
        self.base = None
        self.rotate_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Space), self.viewport)
        self.rotate_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.rotate_shortcut.activated.connect(self.rotate)
        self.close_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.close_shortcut.activated.connect(self.close)

    def start(self):
        self.base, self.mesh = open_scene(offscreen=True)
        try:
            if not isinstance(self.base.win, GraphicsBuffer):
                raise RuntimeError("Panda3D did not create an offscreen graphics buffer")
            self.render_frame()
        except BaseException:
            self.release_scene()
            raise

    def rotate(self):
        self.base.messenger.send("space")
        self.render_frame()

    def render_frame(self):
        self.base.graphicsEngine.renderFrame()
        texture = self.base.win.getScreenshot()
        if texture is None or not texture.hasRamImage():
            raise RuntimeError("Could not read the Panda3D viewport frame")
        width, height = texture.getXSize(), texture.getYSize()
        pixels = bytes(texture.getRamImageAs("RGB"))
        image = QImage(pixels, width, height, width * 3, QImage.Format.Format_RGB888)
        # The framebuffer starts at the bottom left. The flipped image also owns its storage.
        self.viewport.frame = image.mirrored(False, True)
        self.viewport.update()

    def release_scene(self):
        if self.base is not None:
            self.base.destroy()
            self.base = None

    def closeEvent(self, event):
        self.release_scene()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    host = Host()
    host.start()
    host.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
