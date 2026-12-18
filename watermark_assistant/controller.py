# controller.py
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import QObject, QTimer
from PyQt5.QtGui import QImage

from krita import Krita

from .model import Preset
from .renderer import render_watermark, compute_position
from .store import PresetStore
from .dialog import WatermarkDialog
from .preview import PreviewManager


class WatermarkController(QObject):
    """Owns preset state, preview updates, and apply. Dialog is dumb."""

    def __init__(self, plugin_dir: Path, parent=None):
        super().__init__(parent)
        self.plugin_dir = Path(plugin_dir)
        self.store = PresetStore(self.plugin_dir)
        self.preset = self.store.load_last()

        parent_widget = None
        try:
            win = Krita.instance().activeWindow()
            if win:
                parent_widget = win.qwindow()
        except Exception:
            pass
        self.dialog = WatermarkDialog(parent_widget)
        self._connect_dialog()

        self.preview = PreviewManager()
        self.preview.set_images_dir(str(self.store.images_dir_path()))

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._update_preview)

        notifier = Krita.instance().notifier()
        notifier.applicationClosing.connect(self._on_app_closing)

        self.dialog.load_preset(self.preset)
        self.dialog.refresh_preset_list(self.store.list_names())
        self.schedule_preview()

    def show(self):
        self.preview.invalidate_document()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        self.schedule_preview()

    def _connect_dialog(self):
        self.dialog.presetChanged.connect(self.schedule_preview)
        self.dialog.applyRequested.connect(self.apply)
        self.dialog.refreshRequested.connect(self.refresh_canvas)
        self.dialog.savePresetRequested.connect(self.save_preset)
        self.dialog.deletePresetRequested.connect(self.delete_preset)
        self.dialog.loadPresetRequested.connect(self.load_preset)

    def _on_app_closing(self):
        try:
            if self.dialog is not None:
                self.dialog.close()
        except RuntimeError:
            pass
        self.dialog = None

    def _current_from_ui(self) -> Preset:
        p = self.dialog.current_preset()
        # If no new browse happened, keep the previous image file for image type
        if not p.image_file and self.preset.image_file and p.type == "image":
            p.image_file = self.preset.image_file
        # Clear pending once consumed
        self.dialog.take_pending_image()
        self.preset = p
        return p

    def schedule_preview(self):
        self._preview_timer.start(40)

    def _update_preview(self):
        doc = Krita.instance().activeDocument()
        if not doc:
            self.dialog.set_preview(None)
            return

        preset = self._current_from_ui()
        pixmap = self.preview.update(doc, preset, self.dialog.is_zoomed())
        self.dialog.set_preview(pixmap)

    def refresh_canvas(self):
        self.preview.invalidate_document()
        self.schedule_preview()

    def apply(self):
        doc = Krita.instance().activeDocument()
        if not doc:
            return
        preset = self._current_from_ui()
        self.store.save_last(preset)

        # Full resolution, opacity left to the layer
        wm = render_watermark(
            preset, doc.width(), doc.height(),
            images_dir=str(self.store.images_dir_path()),
            max_long_side=0,
            bake_opacity=False,
        )
        if wm.isNull() or wm.width() == 0:
            return

        x, y = compute_position(preset, doc.width(), doc.height(), wm.width(), wm.height())

        if wm.format() != QImage.Format_ARGB32:
            wm = wm.convertToFormat(QImage.Format_ARGB32)

        layer = doc.createNode("[watermark]", "paintlayer")
        doc.rootNode().addChildNode(layer, None)

        ptr = wm.bits()
        ptr.setsize(wm.byteCount())
        from PyQt5.QtCore import QByteArray
        ba = QByteArray(ptr.asstring())
        layer.setPixelData(ba, x, y, wm.width(), wm.height())
        layer.setBlendingMode(preset.blend_mode)
        layer.setOpacity(int(preset.opacity * 2.55))

        doc.setActiveNode(layer)
        doc.refreshProjection()

        # Force the preview to pick up the newly applied layer
        self.preview.invalidate_document()
        self.schedule_preview()

    def save_preset(self, name: str):
        preset = self._current_from_ui()
        preset.name = name
        if self.store.save(preset):
            self.store.save_last(preset)
            self.dialog.refresh_preset_list(self.store.list_names(), name)

    def delete_preset(self, name: str):
        if self.store.delete(name):
            self.dialog.refresh_preset_list(self.store.list_names())

    def load_preset(self, name: str):
        loaded = self.store.load(name)
        if loaded:
            self.preset = loaded
            self.dialog.load_preset(loaded)
            self.schedule_preview()
