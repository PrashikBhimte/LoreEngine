"""Read-only story channels available to authored gameplay overlays."""

STORY_SCREENS = {"hud": "HUD", "choice": "Choice", "ending": "Ending", "script": "Script Screen",
                 "note": "Note"}
CHANNELS = {
    "hud": ("hud.crosshair", "hud.inventory", "hud.prompt", "hud.message", "hud.controls",
            "story.chapter", "story.objective", "story.subtitle", "story.notice"),
    "choice": ("story.chapter", "story.objective", "story.subtitle", "story.choices",
               "story.binding.interact", "story.binding.flashlight"),
    "ending": ("story.ending.title", "story.ending.text", "story.objective", "story.notice"),
    "script": ("ui.title", "ui.body", "ui.message"),
    "note": ("note.title", "note.body", "note.controls"),
}


def validate_story_layout(screen, layout):
    allowed = set(CHANNELS[screen])
    for item in layout.widgets:
        if (item.action and not (screen == "script" and item.action in ("script_1", "script_2", "script_3", "script_4"))) or item.kind in ("slider", "dropdown", "toggle", "key_capture", "progress", "action_list"):
            raise ValueError("Story overlays use read-only labels; choice input uses numbered keys.")
        if item.channel and (item.channel not in allowed or item.kind not in ("label", "body")):
            raise ValueError(f"Invalid {screen} channel: {item.channel}")
