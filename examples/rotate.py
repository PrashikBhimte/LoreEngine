"""Trusted example for the Stage 04 scripting workflow."""

from loreengine.sdk import Behaviour, exposed


class Script(Behaviour):
    speed = exposed(45.0, minimum=-360.0, maximum=360.0)

    def on_start(self, context):
        self.cube = context.entity

    def on_update(self, seconds):
        self.cube.rotate(heading=self.speed * seconds)
