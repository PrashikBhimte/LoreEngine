"""Play an imported WAV, demonstrate live gains, and stop on a timer."""

from uuid import UUID

from loreengine.sdk import Behaviour, exposed


class Script(Behaviour):
    audio_id = exposed("")

    def on_start(self, context):
        self.context = context
        track = UUID(self.audio_id)
        context.play_music(track)
        context.after(2, lambda: context.set_audio_gain("music", 0.25))
        context.after(4, lambda: context.set_audio_gain("music", 1.0))
        context.after(6, context.stop_music)
        context.after(7, lambda: context.play_music(track, loop=False))

    def on_stop(self):
        self.context.stop_music()
