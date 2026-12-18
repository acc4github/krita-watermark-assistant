# dialog.py
from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QRadioButton, QButtonGroup, QSlider, QSpinBox, QDoubleSpinBox,
    QComboBox, QListWidget, QTextEdit, QGroupBox, QFileDialog,
    QLineEdit, QFontComboBox, QColorDialog, QCheckBox, QWidget
)
from PyQt5.QtGui import QFont

from .model import Preset, SUPPORTED_BLEND_MODES


class WatermarkDialog(QDialog):
    """UI only. Emits signals; does not touch the document."""

    presetChanged = pyqtSignal()
    applyRequested = pyqtSignal()
    refreshRequested = pyqtSignal()
    savePresetRequested = pyqtSignal(str)
    deletePresetRequested = pyqtSignal(str)
    loadPresetRequested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Watermark Assistant")
        self.setWindowFlags(self.windowFlags() | Qt.Window)
        self._building = False
        self._build_ui()
        self._connect()

    def _build_ui(self):
        root = QHBoxLayout(self)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        type_box = QGroupBox("Type")
        type_layout = QHBoxLayout(type_box)
        self.radio_text = QRadioButton("Text")
        self.radio_image = QRadioButton("Image")
        self.type_group = QButtonGroup(self)
        self.type_group.addButton(self.radio_text)
        self.type_group.addButton(self.radio_image)
        type_layout.addWidget(self.radio_text)
        type_layout.addWidget(self.radio_image)
        left_layout.addWidget(type_box)

        self.text_widget = QWidget()
        text_layout = QVBoxLayout(self.text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)

        font_row = QHBoxLayout()
        self.font_combo = QFontComboBox()
        self.font_combo.setMaximumWidth(180)
        self.font_size = QSpinBox()
        self.font_size.setRange(6, 200)
        self.font_size.setValue(20)
        self.font_size.setMaximumWidth(60)
        self.btn_bold = QPushButton("B")
        self.btn_bold.setCheckable(True)
        self.btn_bold.setFixedSize(28, 26)
        self.btn_bold.setAutoDefault(False)
        self.btn_bold.setDefault(False)
        f = self.btn_bold.font()
        f.setBold(True)
        self.btn_bold.setFont(f)
        self.btn_italic = QPushButton("I")
        self.btn_italic.setCheckable(True)
        self.btn_italic.setFixedSize(28, 26)
        self.btn_italic.setAutoDefault(False)
        f = self.btn_italic.font()
        f.setItalic(True)
        self.btn_italic.setFont(f)
        self.btn_underline = QPushButton("U")
        self.btn_underline.setCheckable(True)
        self.btn_underline.setFixedSize(28, 26)
        self.btn_underline.setAutoDefault(False)
        f = self.btn_underline.font()
        f.setUnderline(True)
        self.btn_underline.setFont(f)
        self.btn_strike = QPushButton("S")
        self.btn_strike.setCheckable(True)
        self.btn_strike.setFixedSize(28, 26)
        self.btn_strike.setAutoDefault(False)
        f = self.btn_strike.font()
        f.setStrikeOut(True)
        self.btn_strike.setFont(f)
        self.btn_color = QPushButton("Color")
        self.btn_color.setAutoDefault(False)
        font_row.addWidget(self.font_combo)
        font_row.addWidget(self.font_size)
        font_row.addWidget(self.btn_bold)
        font_row.addWidget(self.btn_italic)
        font_row.addWidget(self.btn_underline)
        font_row.addWidget(self.btn_strike)
        font_row.addWidget(self.btn_color)
        font_row.addStretch()
        text_layout.addLayout(font_row)

        second_row = QHBoxLayout()
        second_row.addWidget(QLabel("Line"))
        self.line_spacing = QSpinBox()
        self.line_spacing.setRange(50, 300)
        self.line_spacing.setValue(100)
        self.line_spacing.setSuffix("%")
        self.line_spacing.setMaximumWidth(70)
        second_row.addWidget(self.line_spacing)
        second_row.addSpacing(12)
        self.outline_check = QCheckBox("Outline")
        self.outline_width = QDoubleSpinBox()
        self.outline_width.setRange(0.1, 20.0)
        self.outline_width.setSingleStep(0.1)
        self.outline_width.setDecimals(1)
        self.outline_width.setValue(2.0)
        self.outline_width.setMaximumWidth(64)
        self.btn_outline_color = QPushButton("Color")
        self.btn_outline_color.setAutoDefault(False)
        second_row.addWidget(self.outline_check)
        second_row.addWidget(self.outline_width)
        second_row.addWidget(self.btn_outline_color)
        second_row.addStretch()
        text_layout.addLayout(second_row)

        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Watermark text…")
        self.text_edit.setFixedHeight(70)
        text_layout.addWidget(self.text_edit)
        left_layout.addWidget(self.text_widget)

        self.image_widget = QWidget()
        img_layout = QHBoxLayout(self.image_widget)
        img_layout.setContentsMargins(0, 0, 0, 0)
        self.image_label = QLabel("(no image)")
        self.btn_browse = QPushButton("Browse…")
        img_layout.addWidget(self.image_label, 1)
        img_layout.addWidget(self.btn_browse)
        left_layout.addWidget(self.image_widget)

        adj = QGroupBox("Adjustments")
        adj_layout = QVBoxLayout(adj)

        def slider_row(label: str, slider: QSlider, spin: QSpinBox):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addWidget(slider, 1)
            row.addWidget(spin)
            adj_layout.addLayout(row)

        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(1, 100)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(1, 100)
        slider_row("Size %", self.size_slider, self.size_spin)

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_spin = QSpinBox()
        self.opacity_spin.setRange(0, 100)
        slider_row("Opacity", self.opacity_slider, self.opacity_spin)

        self.padding_slider = QSlider(Qt.Horizontal)
        self.padding_slider.setRange(0, 25)
        self.padding_spin = QSpinBox()
        self.padding_spin.setRange(0, 25)
        slider_row("Padding %", self.padding_slider, self.padding_spin)

        blend_row = QHBoxLayout()
        blend_row.addWidget(QLabel("Blend"))
        self.blend_combo = QComboBox()
        self.blend_combo.addItems(SUPPORTED_BLEND_MODES)
        blend_row.addWidget(self.blend_combo, 1)
        adj_layout.addLayout(blend_row)
        left_layout.addWidget(adj)

        preview_area = QHBoxLayout()

        v_box = QGroupBox()
        v_layout = QVBoxLayout(v_box)
        self.v_slider = QSlider(Qt.Vertical)
        self.v_slider.setRange(0, 100)
        self.v_slider.setInvertedAppearance(True)
        v_layout.addWidget(self.v_slider, 1)
        self.v_spin = QSpinBox()
        self.v_spin.setRange(0, 100)
        self.v_spin.setMaximumWidth(52)
        v_layout.addWidget(self.v_spin)
        self.btn_v_center = QPushButton("Ctr")
        self.btn_v_center.setFixedWidth(36)
        v_layout.addWidget(self.btn_v_center)
        preview_area.addWidget(v_box)

        center = QVBoxLayout()
        self.preview_label = QLabel("Preview")
        self.preview_label.setMinimumSize(300, 300)
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMargin(0)
        self.preview_label.setStyleSheet("border: 1px solid palette(mid); background: palette(base);")
        self.preview_label.setScaledContents(False)
        center.addWidget(self.preview_label, 1)

        h_row = QHBoxLayout()
        self.h_slider = QSlider(Qt.Horizontal)
        self.h_slider.setRange(0, 100)
        h_row.addWidget(self.h_slider, 1)
        self.h_spin = QSpinBox()
        self.h_spin.setRange(0, 100)
        self.h_spin.setMaximumWidth(52)
        h_row.addWidget(self.h_spin)
        self.btn_h_center = QPushButton("Ctr")
        self.btn_h_center.setFixedWidth(36)
        h_row.addWidget(self.btn_h_center)
        center.addLayout(h_row)

        self.zoom_check = QCheckBox("Zoom to watermark")
        center.addWidget(self.zoom_check)
        preview_area.addLayout(center, 1)

        left_layout.addLayout(preview_area, 1)

        action_row = QHBoxLayout()
        self.btn_refresh = QPushButton("Refresh Canvas")
        self.btn_apply = QPushButton("Apply")
        self.btn_cancel = QPushButton("Close")
        action_row.addWidget(self.btn_refresh)
        action_row.addWidget(self.btn_apply)
        action_row.addWidget(self.btn_cancel)
        left_layout.addLayout(action_row)

        root.addWidget(left)

        preset_box = QGroupBox("Presets")
        preset_box.setMinimumWidth(200)
        preset_box.setMaximumWidth(260)
        preset_layout = QVBoxLayout(preset_box)
        self.preset_list = QListWidget()
        preset_layout.addWidget(self.preset_list, 1)
        self.preset_name = QLineEdit()
        self.preset_name.setPlaceholderText("Preset name")
        preset_layout.addWidget(self.preset_name)
        btn_row = QHBoxLayout()
        self.btn_save = QPushButton("Save")
        self.btn_delete = QPushButton("Delete")
        btn_row.addWidget(self.btn_save)
        btn_row.addWidget(self.btn_delete)
        preset_layout.addLayout(btn_row)
        root.addWidget(preset_box)

        self.resize(780, 620)

    def _connect(self):
        for slider, spin in (
            (self.size_slider, self.size_spin),
            (self.opacity_slider, self.opacity_spin),
            (self.padding_slider, self.padding_spin),
            (self.h_slider, self.h_spin),
            (self.v_slider, self.v_spin),
        ):
            slider.valueChanged.connect(spin.setValue)
            spin.valueChanged.connect(slider.setValue)

        self.btn_h_center.clicked.connect(lambda: self.h_slider.setValue(50))
        self.btn_v_center.clicked.connect(lambda: self.v_slider.setValue(50))

        for w in (
            self.radio_text, self.radio_image,
            self.font_combo, self.font_size, self.line_spacing,
            self.btn_bold, self.btn_italic, self.btn_underline, self.btn_strike,
            self.outline_check, self.outline_width,
            self.size_slider, self.opacity_slider, self.padding_slider,
            self.blend_combo, self.h_slider, self.v_slider,
            self.zoom_check,
        ):
            if hasattr(w, "valueChanged"):
                w.valueChanged.connect(self._emit_changed)
            elif hasattr(w, "currentIndexChanged"):
                w.currentIndexChanged.connect(self._emit_changed)
            elif hasattr(w, "toggled"):
                w.toggled.connect(self._emit_changed)
            elif hasattr(w, "currentFontChanged"):
                w.currentFontChanged.connect(self._emit_changed)

        self.text_edit.textChanged.connect(self._emit_changed)
        self.btn_color.clicked.connect(self._pick_text_color)
        self.btn_outline_color.clicked.connect(self._pick_outline_color)
        self.btn_browse.clicked.connect(self._browse)

        self.btn_refresh.clicked.connect(self.refreshRequested.emit)
        self.btn_apply.clicked.connect(self.applyRequested.emit)
        self.btn_cancel.clicked.connect(self.close)
        self.btn_save.clicked.connect(self._on_save)
        self.btn_delete.clicked.connect(self._on_delete)
        self.preset_list.currentTextChanged.connect(self._on_load)

        self.radio_text.toggled.connect(self._update_visibility)

    def _emit_changed(self, *args):
        if not self._building:
            self.presetChanged.emit()

    def _update_visibility(self):
        # Restore size after the layout pass so Text/Image switch cannot grow the dialog
        size = self.size()
        is_text = self.radio_text.isChecked()
        self.text_widget.setVisible(is_text)
        self.image_widget.setVisible(not is_text)
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.resize(size))

    def load_preset(self, p: Preset):
        self._building = True
        try:
            self.radio_text.setChecked(p.type == "text")
            self.radio_image.setChecked(p.type == "image")
            self.font_combo.setCurrentFont(QFont(p.font_family))
            self.font_size.setValue(p.font_size)
            self.btn_bold.setChecked(p.bold)
            self.btn_italic.setChecked(p.italic)
            self.btn_underline.setChecked(p.underline)
            self.btn_strike.setChecked(p.strikethrough)
            self.line_spacing.setValue(int(p.line_spacing))
            self.outline_check.setChecked(p.outline_enabled)
            self.outline_width.setValue(p.outline_width)
            self.text_edit.setPlainText(p.text or "")
            self.size_slider.setValue(int(p.size_percent))
            self.opacity_slider.setValue(int(p.opacity))
            self.padding_slider.setValue(int(p.padding))
            idx = self.blend_combo.findText(p.blend_mode)
            if idx >= 0:
                self.blend_combo.setCurrentIndex(idx)
            self.h_slider.setValue(int(p.h_offset))
            self.v_slider.setValue(int(p.v_offset))
            self.preset_name.setText(p.name or "")
            if p.image_file:
                self.set_image_filename(p.image_file)
            else:
                self.set_image_filename("")
            self._text_color = p.text_color
            self._outline_color = p.outline_color
        finally:
            self._building = False
            self._update_visibility()

    def current_preset(self) -> Preset:
        p = Preset()
        p.type = "text" if self.radio_text.isChecked() else "image"
        p.text = self.text_edit.toPlainText()
        p.font_family = self.font_combo.currentFont().family()
        p.font_size = self.font_size.value()
        p.bold = self.btn_bold.isChecked()
        p.italic = self.btn_italic.isChecked()
        p.underline = self.btn_underline.isChecked()
        p.strikethrough = self.btn_strike.isChecked()
        p.line_spacing = float(self.line_spacing.value())
        p.outline_enabled = self.outline_check.isChecked()
        p.outline_width = self.outline_width.value()
        p.text_color = getattr(self, "_text_color", "#ffffff")
        p.outline_color = getattr(self, "_outline_color", "#000000")
        p.size_percent = float(self.size_slider.value())
        p.opacity = float(self.opacity_slider.value())
        p.padding = float(self.padding_slider.value())
        p.blend_mode = self.blend_combo.currentText()
        p.h_offset = float(self.h_slider.value())
        p.v_offset = float(self.v_slider.value())
        p.name = self.preset_name.text().strip() or "Untitled"
        # Include pending browse path if the user just selected one
        pending = getattr(self, "_pending_image", "")
        if pending:
            p.image_file = pending
        return p.normalized()

    def set_image_filename(self, name: str):
        self._image_full_name = name or ""
        self._update_image_label()

    def _update_image_label(self):
        full = getattr(self, "_image_full_name", "") or "(no image)"
        if full == "(no image)":
            self.image_label.setText(full)
            self.image_label.setToolTip("")
            return
        # Elide middle so a long filename doesn't widen the dialog
        avail = max(40, self.image_label.width() - 8)
        metrics = self.image_label.fontMetrics()
        elided = metrics.elidedText(full, Qt.ElideMiddle, avail)
        self.image_label.setText(elided)
        self.image_label.setToolTip(full)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_preview()
        self._update_image_label()

    def refresh_preset_list(self, names: list, select: str = ""):
        self.preset_list.blockSignals(True)
        self.preset_list.clear()
        self.preset_list.addItems(names)
        if select:
            items = self.preset_list.findItems(select, Qt.MatchExactly)
            if items:
                self.preset_list.setCurrentItem(items[0])
        self.preset_list.blockSignals(False)

    def set_preview(self, pixmap):
        self._last_pixmap = pixmap
        self._apply_preview()

    def _apply_preview(self):
        pixmap = getattr(self, "_last_pixmap", None)
        if pixmap and not pixmap.isNull():
            target = self.preview_label.contentsRect().size()
            if target.width() > 10 and target.height() > 10:
                scaled = pixmap.scaled(target, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.preview_label.setPixmap(scaled)
            else:
                self.preview_label.setPixmap(pixmap)
        else:
            self.preview_label.setText("No preview")

    def showEvent(self, event):
        super().showEvent(event)
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(0, self._apply_preview)
        self.text_edit.setFocus()

    def is_zoomed(self) -> bool:
        return self.zoom_check.isChecked()

    def _pick_text_color(self):
        from PyQt5.QtGui import QColor
        c = QColorDialog.getColor(parent=self)
        if c.isValid():
            self._text_color = c.name()
            self._emit_changed()

    def _pick_outline_color(self):
        from PyQt5.QtGui import QColor
        c = QColorDialog.getColor(parent=self)
        if c.isValid():
            self._outline_color = c.name()
            self._emit_changed()

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select watermark image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)"
        )
        if path:
            self._pending_image = path
            self.set_image_filename(path.split("/")[-1].split("\\")[-1])
            self._emit_changed()

    def take_pending_image(self) -> str:
        path = getattr(self, "_pending_image", "")
        self._pending_image = ""
        return path

    def _on_save(self):
        name = self.preset_name.text().strip()
        if name:
            self.savePresetRequested.emit(name)

    def _on_delete(self):
        item = self.preset_list.currentItem()
        if item:
            self.deletePresetRequested.emit(item.text())

    def _on_load(self, name: str):
        if name:
            self.loadPresetRequested.emit(name)
