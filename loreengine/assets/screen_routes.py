"""Engine actions and data available to the built-in screen routes."""


ROUTES = {
    "settings": ("Settings", ("reset_settings", "back"), ("back",)),
    "display_confirm": ("Confirm Display", ("revert", "keep"), ("revert", "keep")),
    "pause": ("Pause", ("resume", "save_screen", "load", "settings", "main", "quit"), ("resume", "main")),
    "loading": ("Loading", ("quit",), ("quit",)),
    "load_error": ("Loading Error", ("retry", "main", "quit"), ("retry", "main", "quit")),
    "save": ("Save Game", ("back",), ("back",)),
    "load": ("Load Game", ("back",), ("back",)),
    "overwrite": ("Overwrite Save", ("cancel", "overwrite"), ("cancel", "overwrite")),
    "about": ("About", ("back",), ("back",)),
    "credits": ("Credits", ("asset_credits", "back"), ("back",)),
    "licenses": ("Licenses", ("back",), ("back",)),
    "notice_error": ("Notice Error", ("back",), ("back",)),
}
ROW_ROUTES = {"save", "load", "licenses"}
SETTINGS_FIELDS = ("master", "music", "effects", "sensitivity")
INPUT_FIELDS = ("forward", "backward", "left", "right", "interact", "flashlight")
BINDINGS = {
    "settings": {
        **{f"settings.{field}": ("slider", "progress") for field in SETTINGS_FIELDS},
        **{f"settings.key.{field}": ("key_capture",) for field in INPUT_FIELDS},
        "display.resolution": ("dropdown",),
        "display.fullscreen": ("toggle",),
    },
    "display_confirm": {"display.seconds": ("label", "body"), "display.time": ("progress",)},
    "loading": {"loading.status": ("label", "body"), "loading.progress": ("progress",)},
}
TEXT_WIDGETS = ("label", "body")


def validate_route(route, layout):
    title, allowed, required = ROUTES[route]
    actions = {item.action for item in layout.widgets if item.kind == "button"}
    if not actions.issubset(allowed):
        raise ValueError(f"{title} contains an action unavailable on that screen.")
    if not set(required).issubset(actions):
        missing = ", ".join(name.replace("_", " ") for name in required if name not in actions)
        raise ValueError(f"{title} needs these actions: {missing}.")
    lists = [item for item in layout.widgets if item.kind == "action_list"]
    if len(lists) != int(route in ROW_ROUTES):
        raise ValueError(f"{title} {'needs' if route in ROW_ROUTES else 'cannot use'} an Action List widget.")
    for item in layout.widgets:
        if item.channel == "screen.message" and item.kind not in TEXT_WIDGETS:
            raise ValueError("The screen message needs a label or body widget.")
        if item.channel.startswith(("settings.", "display.", "loading.")):
            if item.kind not in BINDINGS.get(route, {}).get(item.channel, ()):
                raise ValueError(f"{item.channel} cannot bind to this widget on {title}.")
