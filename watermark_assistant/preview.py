# preview.py
from __future__ import annotations

import math
from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPainter, QPixmap

from .model import Preset
from .renderer import (
    render_watermark, compute_position, composition_mode_for, natural_height
)


class PreviewManager:
    """Document thumbnail + budgeted watermark compositing.

    Preview watermarks are rendered under a fixed pixel budget, then scaled
    by the same ratio the target height was reduced, so visual size matches apply.
    """

    PREVIEW_WATERMARK_BUDGET = 256

    def __init__(self):
        self._doc_thumb: Optional[QImage] = None
        self._doc_sig = None
        self._wm: Optional[QImage] = None
        self._wm_key = None
        self._images_dir: str = ""

    def set_images_dir(self, path: str):
        self._images_dir = path

    def invalidate_document(self):
        self._doc_thumb = None
        self._doc_sig = None

    def _target_long_side(self, doc_w: int, doc_h: int) -> int:
        long_side = max(doc_w, doc_h)
        return min(long_side, int(180 * math.log2(max(2, long_side))))

    def update(self, doc, preset: Preset, zoomed: bool) -> Optional[QPixmap]:
        if not doc:
            return None

        doc_w, doc_h = doc.width(), doc.height()
        sig = (id(doc), doc_w, doc_h)

        if sig != self._doc_sig or self._doc_thumb is None:
            target = self._target_long_side(doc_w, doc_h)
            scale = target / max(doc_w, doc_h)
            thumb_w = max(1, int(doc_w * scale))
            thumb_h = max(1, int(doc_h * scale))
            try:
                thumb = doc.thumbnail(thumb_w, thumb_h)
            except Exception:
                thumb = None
            if thumb and not thumb.isNull():
                self._doc_thumb = QImage(thumb)
            else:
                self._doc_thumb = QImage(thumb_w, thumb_h, QImage.Format_ARGB32_Premultiplied)
                self._doc_thumb.fill(0)
            self._doc_sig = sig

        if self._doc_thumb is None or self._doc_thumb.isNull():
            return None

        tw, th = self._doc_thumb.width(), self._doc_thumb.height()
        natural_h = natural_height(tw, th, preset.size_percent)
        budgeted_h = min(natural_h, self.PREVIEW_WATERMARK_BUDGET)

        key = preset.watermark_key() + (self.PREVIEW_WATERMARK_BUDGET, tw, th)
        if key != self._wm_key or self._wm is None:
            self._wm = render_watermark(
                preset, tw, th,
                images_dir=self._images_dir,
                max_long_side=self.PREVIEW_WATERMARK_BUDGET,
                bake_opacity=True,
            )
            self._wm_key = key

        if self._wm is None or self._wm.isNull():
            return QPixmap.fromImage(self._doc_thumb)

        # Scale by the ratio the target height was reduced so size matches apply
        wm = self._wm
        if budgeted_h > 0 and natural_h > budgeted_h:
            s = natural_h / float(budgeted_h)
            wm = wm.scaled(
                max(1, int(wm.width() * s)),
                max(1, int(wm.height() * s)),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )

        canvas = QImage(self._doc_thumb)
        painter = QPainter(canvas)
        painter.setCompositionMode(composition_mode_for(preset.blend_mode))
        x, y = compute_position(preset, canvas.width(), canvas.height(), wm.width(), wm.height())
        painter.drawImage(x, y, wm)
        painter.end()

        if zoomed and wm.width() > 0 and wm.height() > 0:
            view_w = min(canvas.width(), max(1, wm.width() * 2))
            view_h = min(canvas.height(), max(1, wm.height() * 6))
            cx = x + wm.width() / 2.0
            cy = y + wm.height() / 2.0
            left = int(max(0, min(cx - view_w / 2.0, canvas.width() - view_w)))
            top = int(max(0, min(cy - view_h / 2.0, canvas.height() - view_h)))
            canvas = canvas.copy(left, top, view_w, view_h)

        return QPixmap.fromImage(canvas)
