"""Read-only story channels available to authored gameplay overlays."""

STORY_SCREENS = {"hud": "HUD", "choice": "Choice", "ending": "Ending"}
CHANNELS = {
    "hud": ("hud.crosshair", "hud.inventory", "hud.prompt", "hud.message", "hud.controls",
            "story.chapter", "story.objective", "story.subtitle", "story.notice"),
    "choice": ("story.chapter", "story.objective", "story.subtitle", "story.choices",
               "story.binding.interact", "story.binding.flashlight"),
    "ending": ("story.ending.title", "story.ending.text", "story.objective", "story.notice"),
}


def validate_story_layout(screen, layout):
    allowed = set(CHANNELS[screen])
    for item in layout.widgets:
        if item.action or item.kind in ("button", "slider", "dropdown", "toggle", "key_capture", "progress",
                                         "action_list"):
            raise ValueError("Story overlays use read-only labels; choice input uses numbered keys.")
        if item.channel and (item.channel not in allowed or item.kind not in ("label", "body")):
            raise ValueError(f"Invalid {screen} channel: {item.channel}")
