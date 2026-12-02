"""Native read-only story overlay using the shared authored screen geometry."""

from direct.gui.DirectGui import DirectButton, DirectFrame, OnscreenText
from panda3d.core import TextNode, Texture

from loreengine.assets.screen_layout import read_font


class StoryOverlay:
    def __init__(self, runtime, project, layout, images, parent, action=None):
        self.runtime, self.layout = runtime, layout
        self.root = parent.attachNewNode("authored story overlay")
        self.nodes = []
        self.channels = {}
        self.aspect = None
        fonts = [read_font(project.path(key, "font")) for key in (layout.font, *layout.fallback_fonts) if key]
        self.font = fonts[0] if fonts else None
        self.images = images
        self.action = action
        self.resize()

    def resize(self):
        aspect = self.runtime.window.getXSize() / max(1, self.runtime.window.getYSize())
        if aspect == self.aspect:
            return
        self.aspect = aspect
        for node in self.nodes:
            node.destroy()
        self.nodes.clear()
        self.channels.clear()
        self.root.setSx(aspect if self.layout.responsive else min(1, aspect / 1.05))
        for layer, (item, (left, top, width, height)) in enumerate(self.layout.resolve(aspect)):
            x, z = 2 * left - 1 + width, 1 - 2 * top - height
            if item.kind in ("title", "body", "label"):
                node = OnscreenText(parent=self.root, text=item.text, pos=(x, z), scale=2 * item.size,
                                    wordwrap=max(1, width / item.size), fg=item.ink, sort=layer,
                                    align=TextNode.ACenter, mayChange=True,
                                    **({"font": self.font} if self.font else {}))
                if item.channel:
                    self.channels.setdefault(item.channel, []).append((node, item.text))
            elif item.kind == "image":
                image = self.images[item.image]
                texture = Texture("story artwork")
                texture.load(image)
                node = DirectFrame(parent=self.root, pos=(x, 0, z), frameTexture=texture,
                                   frameColor=(1, 1, 1, 1), sortOrder=layer,
                                   frameSize=(-width, width, -height, height))
            elif item.kind == "container":
                node = DirectFrame(parent=self.root, pos=(x, 0, z), frameColor=item.fill,
                                   frameSize=(-width, width, -height, height), sortOrder=layer)
            elif item.kind == "button":
                node = DirectButton(parent=self.root, pos=(x, 0, z), text=item.text,
                                    text_fg=item.ink, text_scale=2 * item.size,
                                    frameColor=item.fill, frameSize=(-width, width, -height, height),
                                    command=self.action, extraArgs=[item.action], sortOrder=layer,
                                    clickSound=None, rolloverSound=None)
            else:
                continue
            self.nodes.append(node)

    def update(self, values):
        self.resize()
        for channel, entries in self.channels.items():
            value = str(values.get(channel, ""))
            for node, prefix in entries:
                node.setText(f"{prefix} {value}".strip() if value else "")

    def close(self):
        for node in self.nodes:
            node.destroy()
        self.root.removeNode()
