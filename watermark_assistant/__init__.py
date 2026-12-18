# __init__.py
from pathlib import Path

from krita import Extension, Krita

from .controller import WatermarkController


class WatermarkExtension(Extension):
    def __init__(self, parent):
        super().__init__(parent)
        self.controller = None

    def setup(self):
        pass

    def createActions(self, window):
        action = window.createAction(
            "watermark_assistant",
            "Watermark Assistant…",
            "tools/scripts"
        )
        action.triggered.connect(self._show)

    def _show(self):
        if self.controller is None:
            plugin_dir = Path(__file__).parent
            self.controller = WatermarkController(plugin_dir)
        self.controller.show()


Krita.instance().addExtension(WatermarkExtension(Krita.instance()))
