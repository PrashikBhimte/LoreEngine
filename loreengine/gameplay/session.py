"""Native first-person movement and interactions for the Stage 05 room."""

import logging

from panda3d.bullet import BulletBoxShape, BulletCapsuleShape, BulletCharacterControllerNode, BulletGhostNode, ZUp
from panda3d.core import BitMask32, PerspectiveLens, Point3, Quat, Spotlight, Vec3

from loreengine.runtime.scene import Transform

from .room import DOOR, KEY, NOTE, ROOM_LIGHT, SPAWN, SWITCH


LOG = logging.getLogger(__name__)
PLAYER_MASK = BitMask32.bit(0)
RAY_MASK = BitMask32.bit(1)
RANGE = 2.4
EYE_HEIGHT = 0.63


class RoomSession:
    def __init__(self, runtime, cues=None, *, scene="room", saved=None, audio_project=None, scripted_door=False,
                 room_layout=None, spawn=None, carried=None, settings=None):
        settings = settings or getattr(getattr(runtime, "_project", None), "settings", None)
        self.walk_speed = settings.walk_speed if settings is not None else 3.7
        self.interaction_range = settings.interaction_range if settings is not None else RANGE
        self.runtime = runtime
        self.cues = cues or {}
        self.audio_project = audio_project
        self.scripted_door = scripted_door
        runtime.gameplay = self
        self.inventory = set()
        self.door_open = False
        self.note_open = False
        self.paused = False
        self.flashlight_on = False
        self.room_light_on = True
        self.exit_reached = False
        self.events = []
        self.custom_state = {}
        self.ui_values = {}
        self.ui_screen = False
        self.ui_available = False
        self.message = ""
        self.message_time = 0.0
        self.yaw = 0.0
        self.pitch = 0.0
        self.scene = scene
        self.room_layout = scene == "room" if room_layout is None else room_layout
        capsule = BulletCapsuleShape(0.32, 1.0, ZUp)
        self.player = BulletCharacterControllerNode(capsule, 0.25, "player")
        self.player.setGravity(9.81)
        self.path = runtime.scene_root.attachNewNode(self.player)
        self.path.setCollideMask(PLAYER_MASK)
        if spawn is None:
            spawn = SPAWN if self.room_layout else (0, -2.1, 0.8)
        self.path.setPos(*(saved["position"] if saved else spawn))
        runtime.world.attachCharacter(self.player)

        self.exit = None
        if self.room_layout:
            self.exit = BulletGhostNode("exit")
            self.exit.addShape(BulletBoxShape(Vec3(0.95, 0.75, 1.45)))
            self.exit_path = runtime.scene_root.attachNewNode(self.exit)
            self.exit_path.setCollideMask(PLAYER_MASK)
            self.exit_path.setPos(0, 6.7, 1.45)
            runtime.world.attachGhost(self.exit)
        self.camera = runtime.view_camera
        self.aim = self.path.attachNewNode("player aim")
        self.aim.setZ(EYE_HEIGHT)
        if self.camera is not None:
            self.camera.reparentTo(self.aim)
            self.camera.setPosHpr(0, 0, 0, 0, 0, 0)
            # The player can stand much closer to a wall than the one-meter
            # default near plane. Keep the room's depth range tight.
            self.camera.node().getLens().setNearFar(0.05, 60)
        spot = Spotlight("flashlight")
        lens = PerspectiveLens()
        lens.setFov(38)
        lens.setNearFar(0.1, 14)
        spot.setLens(lens)
        spot.setColor((1.05, 1.0, 0.86, 1))
        spot.setAttenuation((0.45, 0.10, 0.025))
        self.flashlight = self.aim.attachNewNode(spot)
        try:
            self.room_light = runtime.entity_node(ROOM_LIGHT).find("**/+PointLight")
        except KeyError:
            self.room_light = None
        self.targets = {
            runtime.entity_node(KEY).node(): "key",
            runtime.entity_node(DOOR).node(): "door",
            runtime.entity_node(NOTE).node(): "note",
            runtime.entity_node(SWITCH).node(): "switch",
        } if self.room_layout else {}
        if saved:
            self.restore(saved)
        elif carried:
            state = self.snapshot() | {flag: carried[flag] for flag in ("key", "door", "flashlight")}
            self.restore(state | {"exit": carried["exit"] and not self.room_layout,
                                  "custom_state": carried.get("custom_state", {})})

    def snapshot(self):
        return {
            "scene": self.scene, "position": list(self.path.getPos()), "yaw": self.yaw, "pitch": self.pitch,
            "key": "brass" in self.inventory, "door": self.door_open, "exit": self.exit_reached,
            "room_light": self.room_light_on, "flashlight": self.flashlight_on,
            "custom_state": dict(self.custom_state),
        }

    def restore(self, saved):
        self.custom_state = dict(saved.get("custom_state", {}))
        self.look(saved["yaw"], saved["pitch"])
        if saved["key"]:
            self.inventory.add("brass")
            if self.room_layout:
                self.runtime.hide_rigid_entity(KEY)
        self.door_open = saved["door"]
        if self.door_open and self.room_layout:
            self._open_door()
        self.exit_reached = saved["exit"]
        self.room_light_on = saved["room_light"]
        if not self.room_light_on and self.room_light:
            self.runtime.scene_root.clearLight(self.room_light)
        if saved["flashlight"]:
            self.toggle_flashlight()

    def _open_door(self):
        self.runtime.set_script_transform(DOOR, Transform(position=(2.1, 5, 1.36)))

    def open_scripted_door(self, entity_id):
        if entity_id != DOOR or not self.room_layout:
            raise ValueError("only the exit door can open this passage")
        if self.door_open:
            return
        self._open_door()
        self.door_open = True
        self.events.append("door_opened")
        self.notify("Door unlocked")
        self._sound("door")

    def look(self, yaw, pitch):
        self.yaw = yaw % 360
        self.pitch = max(-85.0, min(85.0, pitch))
        self.aim.setHpr(self.yaw, self.pitch, 0)

    def target(self):
        origin = self.aim.getPos(self.runtime.scene_root)
        forward = self.aim.getQuat(self.runtime.scene_root).getForward()
        ray = self.runtime.world.rayTestClosest(origin, origin + forward * self.interaction_range, RAY_MASK)
        return self.targets.get(ray.getNode()) if ray.hasHit() else None

    def notify(self, message):
        self.message = message
        self.message_time = 2.5

    def _sound(self, name):
        if name in self.cues:
            try:
                self.runtime.script_audio(self.cues[name], project=self.audio_project)
            except (RuntimeError, OSError, ValueError) as exc:
                LOG.warning("Could not play %s cue: %s", name, exc)

    def interact(self):
        if self.paused or self.note_open:
            return
        target = self.target()
        if target == "key" and "brass" not in self.inventory:
            self.inventory.add("brass")
            self.runtime.hide_rigid_entity(KEY)
            self.events.append("key_collected")
            self.notify("Brass key collected")
            self._sound("key")
        elif target == "door" and not self.door_open:
            if self.scripted_door:
                self.runtime.interact_script(DOOR)
                return
            if "brass" not in self.inventory:
                self.notify("Locked. The door needs the brass key.")
                return
            self.open_scripted_door(DOOR)
        elif target == "note":
            self.note_open = True
            self._clear_motion()
            self.events.append("note_read")
        elif target == "switch":
            self.room_light_on = not self.room_light_on
            if self.room_light_on:
                self.runtime.scene_root.setLight(self.room_light)
            else:
                self.runtime.scene_root.clearLight(self.room_light)
            self._sound("switch")

    def toggle_flashlight(self):
        if self.paused or self.note_open:
            return
        self.flashlight_on = not self.flashlight_on
        if self.flashlight_on:
            self.runtime.scene_root.setLight(self.flashlight)
        else:
            self.runtime.scene_root.clearLight(self.flashlight)

    def _clear_motion(self):
        self.runtime.input.clear()
        self.player.setLinearMovement(Vec3(0), False)

    def escape(self):
        if self.note_open:
            self.note_open = False
        else:
            self.set_paused(not self.paused)
            return
        self._clear_motion()

    def set_paused(self, paused):
        self.runtime.set_audio_paused(paused)
        self.paused = paused
        self._clear_motion()

    def lose_focus(self):
        if not self.note_open:
            self.set_paused(True)
        else:
            self._clear_motion()

    def update(self, seconds):
        if self.paused or self.note_open:
            return
        axis = self.runtime.input.axis
        motion = Vec3(axis("right", "left"), axis("forward", "backward"), 0)
        motion.normalize()
        heading = Quat()
        heading.setHpr((self.yaw, 0, 0))
        self.player.setLinearMovement(heading.xform(motion) * self.walk_speed, False)
        self.runtime.advance(seconds)
        self.message_time = max(0, self.message_time - min(seconds, 0.1))
        if self.exit is not None and not self.exit_reached and self.player in self.exit.getOverlappingNodes():
            self.exit_reached = True
            self.events.append("exit_entered")
            self.notify("Exit reached")
            LOG.info("Exit trigger entered")

    def close(self):
        self.runtime.gameplay = None
        if self.camera is not None:
            self.camera.reparentTo(self.runtime.scene_root)
        self.runtime.scene_root.clearLight(self.flashlight)
        if self.exit is not None:
            self.runtime.world.removeGhost(self.exit)
            self.exit_path.removeNode()
        self.runtime.world.removeCharacter(self.player)
        self.path.removeNode()
