"""Qt presentation and interaction for the Panda3D viewport."""

from collections import deque
from dataclasses import replace
from math import cos, hypot, radians, sin
from time import perf_counter
from uuid import UUID

from panda3d.core import Point2, Point3, Quat, Vec3
from PySide6.QtCore import QPointF, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from loreengine.runtime.scene import Transform
from loreengine.runtime.backend import CAMERA_KEYS

from .preview import Preview, VIEWPORT_SIZE


AXES = (("X", QColor("#ff7979")), ("Y", QColor("#83e6a0")), ("Z", QColor("#80baff")))
FRAME_INTERVAL_MS = 33
ASSET_MIME = "application/x-loreengine-asset"
ARROW_KEYS = {
    Qt.Key.Key_Left: "arrow_left", Qt.Key.Key_Right: "arrow_right",
    Qt.Key.Key_Up: "arrow_up", Qt.Key.Key_Down: "arrow_down",
}


class Viewport(QWidget):
    asset_dropped = Signal(object, object)
    warning = Signal(str)

    def __init__(self, document):
        super().__init__()
        self.document = document
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAcceptDrops(True)
        self.setMinimumSize(200, 150)
        self.mode = "Move"
        self.playing = False
        self.collision_debug = False
        self.preview = None
        self.frame = QImage()
        self._render_samples = deque(maxlen=120)
        self.target = Point3(0, 0, 2.4)
        self.yaw, self.pitch, self.distance = 30.0, 19.0, 17.0
        self._drag = None
        self._navigation = None
        self._render_timer = QTimer(
            self, singleShot=True, interval=FRAME_INTERVAL_MS, timerType=Qt.TimerType.PreciseTimer,
        )
        self._render_timer.timeout.connect(self.render)
        document.transform_changed.connect(self.update_transform)
        document.selection_changed.connect(lambda _: self.update())
        self.reload()

    def reload(self, playing=False):
        self.close_preview()
        self.playing = playing
        self.preview = Preview(self.document.scene, playing, self.document.project, self.warning.emit)
        try:
            self.preview.runtime.show_collision_debug(playing and self.collision_debug)
            self.update_camera()
            self.render()
        except BaseException:
            self.close_preview()
            raise

    def close_preview(self):
        self._render_timer.stop()
        self._drag = self._navigation = None
        if self.preview is not None:
            self.preview.close()
            self.preview = None

    def set_collision_debug(self, enabled):
        self.collision_debug = enabled
        if self.preview is not None and self.playing:
            self.preview.runtime.show_collision_debug(enabled)
            self.request_frame()

    def update_transform(self, entity_id):
        if self.preview is not None and not self.playing:
            pose = self.document.scene.component(entity_id, Transform)
            self.preview.runtime.set_preview_transform(entity_id, pose)
            self.request_frame()

    def update_camera(self):
        yaw, pitch = radians(self.yaw), radians(self.pitch)
        offset = Vec3(sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))
        self.preview.camera.setPos(self.target + offset * self.distance)
        self.preview.camera.lookAt(self.target)
        self.request_frame()

    def request_frame(self):
        if not self._render_timer.isActive():
            self._render_timer.start()

    def render_stats(self):
        now = perf_counter()
        recent = [(end, cost) for end, cost in self._render_samples if now - end < 2]
        if not recent:
            return 0, 0, 0
        return len(recent), recent[-1][0] - recent[0][0], 1000 * sum(cost for _, cost in recent) / len(recent)

    def render(self):
        self._render_timer.stop()
        if self.preview is None:
            return
        started = perf_counter()
        texture = self.preview.runtime.render_texture()
        if texture is None or not texture.hasRamImage():
            raise RuntimeError("Could not read the Panda3D viewport")
        width, height = texture.getXSize(), texture.getYSize()
        # Panda stores its color readback in BGR order. Qt can display that
        # directly, without asking Panda to reorder the channels first.
        pixels = bytes(texture.getRamImageAs("BGR"))
        image = QImage(pixels, width, height, width * 3, QImage.Format.Format_BGR888)
        self.frame = image.mirrored(False, True)
        ended = perf_counter()
        self._render_samples.append((ended, ended - started))
        self.update()

    def image_rect(self):
        width, height = VIEWPORT_SIZE
        scale = min(self.width() / width, self.height() / height)
        return QRectF((self.width() - width * scale) / 2, (self.height() - height * scale) / 2,
                      width * scale, height * scale)

    def _image_point(self, position):
        rect = self.image_rect()
        if rect.contains(position):
            return Point2(2 * (position.x() - rect.left()) / rect.width() - 1,
                          1 - 2 * (position.y() - rect.top()) / rect.height())
        return None

    def dragEnterEvent(self, event):
        if not self.playing and event.mimeData().hasFormat(ASSET_MIME):
            event.acceptProposedAction()

    def dropEvent(self, event):
        point = self._image_point(event.position())
        if self.playing or point is None or not event.mimeData().hasFormat(ASSET_MIME):
            return
        try:
            asset_id = UUID(bytes(event.mimeData().data(ASSET_MIME)).decode("ascii"))
        except ValueError:
            return
        near, far = Point3(), Point3()
        if not self.preview.lens.extrude(point, near, far):
            return
        camera = self.preview.runtime.view_camera
        world = self.preview.camera.getParent()
        near, far = world.getRelativePoint(camera, near), world.getRelativePoint(camera, far)
        dz = far.z - near.z
        if abs(dz) < 1e-6:
            return
        distance = (0.02 - near.z) / dz
        if not 0 <= distance <= 1:
            return
        self.asset_dropped.emit(asset_id, tuple(near + (far - near) * distance))
        event.acceptProposedAction()

    def _project(self, node, point):
        camera = self.preview.runtime.view_camera
        projected = Point2()
        if not self.preview.lens.project(camera.getRelativePoint(node, point), projected):
            return None
        rect = self.image_rect()
        return QPointF(rect.left() + (1 + projected.x) * rect.width() / 2,
                       rect.top() + (1 - projected.y) * rect.height() / 2)

    def gizmo(self):
        if self.playing or self.preview is None or self.document.selection is None:
            return None, []
        node = self.preview.runtime.entity_node(self.document.selection)
        parent = node.getParent()
        origin = node.getPos(parent)
        start = self._project(parent, origin)
        if start is None:
            return None, []
        handles = []
        for axis in range(3):
            offset = Vec3(0)
            offset[axis] = max(1.6, self.distance / 9)
            end = self._project(parent, origin + offset)
            if end is not None and hypot(end.x() - start.x(), end.y() - start.y()) > 14:
                handles.append((axis, end, offset[axis]))
        return start, handles

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#191919"))
        if not self.frame.isNull():
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(self.image_rect(), self.frame, QRectF(self.frame.rect()))
        start, handles = self.gizmo()
        if start is not None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(start, 5, 5)
            for axis, end, _ in handles:
                label, color = AXES[axis]
                painter.setPen(QPen(color, 2))
                painter.drawLine(start, end)
                painter.setBrush(color)
                painter.drawEllipse(end, 4, 4)
                painter.drawText(end + QPointF(6, -4), label)
        painter.end()

    def _begin_gizmo(self, point):
        start, handles = self.gizmo()
        if start is None:
            return False
        for axis, end, units in handles:
            if hypot(point.x() - end.x(), point.y() - end.y()) <= 13:
                entity = self.document.selection
                before = self.document.scene.component(entity, Transform)
                self._drag = (entity, before, point, end - start, axis, units)
                return True
        return False

    def mousePressEvent(self, event):
        self.setFocus()
        point = event.position()
        if event.button() in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self._navigation = (event.button(), point)
        elif event.button() == Qt.MouseButton.LeftButton and not self.playing and self.preview is not None:
            if self._begin_gizmo(point):
                return
            projected = self._image_point(point)
            entity = self.preview.pick(projected.x, projected.y) if projected is not None else None
            self.document.select(entity)

    def _drag_pose(self, point):
        _, before, origin, axis_vector, axis, units = self._drag
        delta = point - origin
        length = hypot(axis_vector.x(), axis_vector.y())
        pixels = (delta.x() * axis_vector.x() + delta.y() * axis_vector.y()) / length
        if self.mode == "Move":
            position = list(before.position)
            position[axis] += pixels * units / length
            return replace(before, position=tuple(position))
        if self.mode == "Scale":
            scale = list(before.scale)
            scale[axis] = max(0.05, scale[axis] + pixels / 70)
            return replace(before, scale=tuple(scale))
        direction = Vec3(0)
        direction[axis] = 1
        rotation = Quat()
        rotation.setFromAxisAngle(pixels, direction)
        x, y, z, w = before.rotation
        result = Quat(w, x, y, z) * rotation
        return replace(before, rotation=(result.getI(), result.getJ(), result.getK(), result.getR()))

    def mouseMoveEvent(self, event):
        point = event.position()
        if self._drag is not None:
            self.preview.runtime.set_preview_transform(self._drag[0], self._drag_pose(point))
            self.request_frame()
        elif self._navigation is not None:
            button, previous = self._navigation
            delta = point - previous
            self._navigation = (button, point)
            if button == Qt.MouseButton.RightButton:
                self.yaw -= delta.x() * 0.45
                self.pitch = max(-80, min(85, self.pitch + delta.y() * 0.45))
            else:
                rotation = self.preview.camera.getQuat()
                self.target += rotation.xform(Vec3(-delta.x(), 0, delta.y())) * (self.distance / 600)
            self.update_camera()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag is not None:
            entity = self._drag[0]
            pose = self._drag_pose(event.position())
            self._drag = None
            self.document.edit_transform(entity, pose)
            self.update_transform(entity)
        elif self._navigation is not None and self._navigation[0] == event.button():
            self._navigation = None

    def focusOutEvent(self, event):
        if self._drag is not None:
            entity = self._drag[0]
            self._drag = None
            self.update_transform(entity)
        self._navigation = None
        if self.preview is not None and self.playing:
            self.preview.runtime.input.clear()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        key = ARROW_KEYS.get(event.key(), event.text().lower())
        if self.playing and key in CAMERA_KEYS:
            self.preview.runtime.input.press(key)
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        key = ARROW_KEYS.get(event.key(), event.text().lower())
        if self.playing and key in CAMERA_KEYS:
            if not event.isAutoRepeat():
                self.preview.runtime.input.release(key)
        else:
            super().keyReleaseEvent(event)

    def wheelEvent(self, event):
        steps = event.angleDelta().y() / 120
        self.distance = max(2, min(80, self.distance * 0.88 ** steps))
        self.update_camera()
