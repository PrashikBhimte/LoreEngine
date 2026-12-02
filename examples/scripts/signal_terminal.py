"""Stage 23 example: a project-owned door interaction and saveable signal count."""

from loreengine.sdk import Behaviour


class Script(Behaviour):
    def on_start(self, context):
        self.context = context
        context.ui_on("script_1", self.record_signal)
        context.world_label("SIGNAL", (0, 4.8, 2.9), 0.2)
        if context.state("signals", 0):
            self.show_status()

    def show_status(self):
        context = self.context
        context.ui_set("ui.title", "Signal terminal")
        context.ui_set("ui.body", "Record a signal to unlock the exit.")
        context.ui_set("ui.message", f"Signals recorded: {context.state('signals', 0)}")
        context.ui_show()

    def on_interact(self, context):
        if not context.has_item("brass"):
            context.notify("The signal terminal needs the brass key.")
            return
        self.show_status()

    def record_signal(self):
        count = self.context.state("signals", 0) + 1
        self.context.set_state("signals", count)
        self.context.ui_set("ui.message", f"Signals recorded: {count}")
        self.context.open_door()
        self.context.ui_show(False)
