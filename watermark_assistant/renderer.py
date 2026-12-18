# renderer.py
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from PyQt5.QtCore import Qt
from PyQt5.QtGui import (
    QImage, QPainter, QColor, QFont, QFontMetrics,
    QPainterPath, QPainterPathStroker
)

from .model import Preset


BLEND_MODE_TO_COMPOSITION = {
    "normal":       QPainter.CompositionMode_SourceOver,
    "multiply":     QPainter.CompositionMode_Multiply,
    "screen":       QPainter.CompositionMode_Screen,
    "overlay":      QPainter.CompositionMode_Overlay,
    "darken":       QPainter.CompositionMode_Darken,
    "lighten":      QPainter.CompositionMode_Lighten,
    "color_dodge":  QPainter.CompositionMode_ColorDodge,
    "color_burn":   QPainter.CompositionMode_ColorBurn,
    "hard_light":   QPainter.CompositionMode_HardLight,
    "soft_light":   QPainter.CompositionMode_SoftLight,
    "difference":   QPainter.CompositionMode_Difference,
    "exclusion":    QPainter.CompositionMode_Exclusion,
}


def composition_mode_for(blend_mode: str) -> QPainter.CompositionMode:
    return BLEND_MODE_TO_COMPOSITION.get(blend_mode, QPainter.CompositionMode_SourceOver)


def natural_height(doc_w: int, doc_h: int, size_percent: float) -> int:
    """Height the watermark should occupy relative to the document."""
    ref = (doc_w + doc_h) / 2.0
    return max(1, int(ref * size_percent / 100.0))


def render_watermark(preset: Preset, doc_w: int, doc_h: int, images_dir: str = "",
                     max_long_side: int = 0, bake_opacity: bool = True) -> QImage:
    """Render watermark relative to the document.

    max_long_side > 0 clamps the render target *before* any drawing (preview).
    bake_opacity=False leaves the image opaque (apply uses layer opacity).
    """
    p = preset.normalized()
    target_h = natural_height(doc_w, doc_h, p.size_percent)
    if max_long_side > 0 and target_h > max_long_side:
        target_h = max_long_side

    if p.type == "image":
        img = _render_image(p, target_h, images_dir)
    else:
        img = _render_text(p, target_h)

    img = _crop_to_content(img)
    if bake_opacity and p.opacity < 99.9:
        img = _apply_opacity(img, p.opacity)
    return img


def compute_position(preset: Preset, doc_w: int, doc_h: int, wm_w: int, wm_h: int) -> Tuple[int, int]:
    p = preset.normalized()
    pad_x = int(doc_w * p.padding / 100.0)
    pad_y = int(doc_h * p.padding / 100.0)
    usable_w = max(1, doc_w - 2 * pad_x)
    usable_h = max(1, doc_h - 2 * pad_y)

    if wm_w >= usable_w:
        x = pad_x + (usable_w - wm_w) / 2.0
    else:
        x = pad_x + (usable_w - wm_w) * (p.h_offset / 100.0)

    if wm_h >= usable_h:
        y = pad_y + (usable_h - wm_h) / 2.0
    else:
        y = pad_y + (usable_h - wm_h) * (p.v_offset / 100.0)

    return int(x), int(y)


def _render_text(preset: Preset, target_h: int) -> QImage:
    lines = (preset.text or "Watermark").splitlines() or [" "]

    # Measure at the user's font size, then scale to hit target_h
    ref_font = QFont(preset.font_family or "Sans Serif", preset.font_size)
    ref_font.setBold(preset.bold)
    ref_font.setItalic(preset.italic)
    ref_metrics = QFontMetrics(ref_font)

    ref_line_h = ref_metrics.height()
    spacing = preset.line_spacing / 100.0
    ref_step = max(1, int(ref_line_h * spacing))
    ref_total_h = ref_step * max(1, len(lines) - 1) + ref_line_h
    if ref_total_h <= 0:
        return _empty(target_h)

    final_size = max(1, int(preset.font_size * target_h / ref_total_h))

    font = QFont(preset.font_family or "Sans Serif", final_size)
    font.setBold(preset.bold)
    font.setItalic(preset.italic)
    # Do not set underline/strikeOut — we draw those as separate paths.
    metrics = QFontMetrics(font)

    line_h = metrics.height()
    step = max(1, int(line_h * spacing))
    max_w = max((metrics.horizontalAdvance(line) for line in lines), default=1)
    total_h = step * max(1, len(lines) - 1) + line_h

    outline_px = 0.0
    if preset.outline_enabled and preset.outline_width > 0.0:
        outline_px = max(0.0, (preset.outline_width / 100.0) * 4.0 * target_h)

    pad = 4 + int(outline_px + 2)
    img = QImage(max(1, max_w + pad * 2), max(1, total_h + pad * 2),
                 QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.TextAntialiasing, True)

    color = QColor(preset.text_color)
    outline_color = QColor(preset.outline_color)

    text_paths = []
    underline_paths = []
    strike_paths = []

    for i, line in enumerate(lines):
        y = pad + metrics.ascent() + i * step
        path = QPainterPath()
        path.addText(pad, y, font, line)
        text_paths.append(path)

        if preset.underline or preset.strikethrough:
            adv = metrics.horizontalAdvance(line)
            thick = max(1, int(metrics.lineWidth() or 1))
            if preset.underline:
                uy = y + metrics.underlinePos()
                up = QPainterPath()
                up.addRect(pad, uy - thick / 2.0, adv, thick)
                underline_paths.append(up)
            if preset.strikethrough:
                sy = y - metrics.strikeOutPos()
                sp = QPainterPath()
                sp.addRect(pad, sy - thick / 2.0, adv, thick)
                strike_paths.append(sp)

    def draw(paths, outline_scale: float = 1.0):
        if not paths:
            return
        if outline_px > 0.0:
            stroker = QPainterPathStroker()
            stroker.setWidth(max(0.5, outline_px * outline_scale))
            stroker.setJoinStyle(Qt.RoundJoin)
            stroker.setCapStyle(Qt.RoundCap)
            painter.setPen(Qt.NoPen)
            for path in paths:
                painter.setBrush(outline_color)
                painter.drawPath(stroker.createStroke(path))
                painter.setBrush(color)
                painter.drawPath(path)
        else:
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            for path in paths:
                painter.drawPath(path)

    # Underline under text, strikethrough over text. Thinner decoration outlines.
    draw(underline_paths, 0.6)
    draw(text_paths, 1.0)
    draw(strike_paths, 0.6)

    painter.end()
    return img


def _render_image(preset: Preset, target_h: int, images_dir: str) -> QImage:
    if not preset.image_file or not images_dir:
        return _empty(target_h)
    path = Path(images_dir) / preset.image_file
    img = QImage(str(path))
    if img.isNull():
        return _empty(target_h)
    return img.scaledToHeight(target_h, Qt.SmoothTransformation)


def _apply_opacity(image: QImage, opacity_percent: float) -> QImage:
    result = QImage(image.size(), QImage.Format_ARGB32_Premultiplied)
    result.fill(Qt.transparent)
    painter = QPainter(result)
    painter.setOpacity(opacity_percent / 100.0)
    painter.drawImage(0, 0, image)
    painter.end()
    return result


def _crop_to_content(image: QImage) -> QImage:
    if image.isNull() or image.width() <= 0 or image.height() <= 0:
        return image
    w, h = image.width(), image.height()

    def row_has_ink(y: int) -> bool:
        return any((image.pixel(x, y) >> 24) > 8 for x in range(w))

    def col_has_ink(x: int, y0: int, y1: int) -> bool:
        return any((image.pixel(x, y) >> 24) > 8 for y in range(y0, y1 + 1))

    top = next((y for y in range(h) if row_has_ink(y)), h)
    if top >= h:
        return image
    bottom = next((y for y in range(h - 1, top - 1, -1) if row_has_ink(y)), top)
    left = next((x for x in range(w) if col_has_ink(x, top, bottom)), 0)
    right = next((x for x in range(w - 1, left - 1, -1) if col_has_ink(x, top, bottom)), left)
    return image.copy(left, top, right - left + 1, bottom - top + 1)


def _empty(height: int) -> QImage:
    img = QImage(max(1, height), max(1, height), QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    return img
