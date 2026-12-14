import os
import threading
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as Item

class TrayController:
    def __init__(self, on_show, on_settings, on_break, on_exit, icon_path=None):
        self.on_show = on_show
        self.on_settings = on_settings
        self.on_break = on_break
        self.on_exit = on_exit
        self.icon_path = icon_path
        self.icon = None

    def _image(self):
        if self.icon_path and os.path.isfile(self.icon_path):
            return Image.open(self.icon_path).convert("RGBA")
        image = Image.new("RGBA", (64, 64), (59, 42, 34, 255))
        draw = ImageDraw.Draw(image)
        draw.ellipse((12, 12, 52, 52), fill=(230, 185, 138, 255))
        draw.arc((20, 19, 44, 43), 0, 180, fill=(59, 42, 34, 255), width=3)
        return image

    def start(self):
        menu = pystray.Menu(
            Item("Open BreakFlow", lambda icon, item: self.on_show(), default=True),
            Item("Take a break now", lambda icon, item: self.on_break()),
            Item("Settings", lambda icon, item: self.on_settings()),
            Item("Exit", lambda icon, item: self.on_exit())
        )
        self.icon = pystray.Icon("BreakFlow", self._image(), "BreakFlow", menu)
        threading.Thread(target=self.icon.run, daemon=True).start()

    def stop(self):
        if self.icon:
            self.icon.stop()
