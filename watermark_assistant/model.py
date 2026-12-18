# model.py
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional


SUPPORTED_BLEND_MODES = [
    "normal", "multiply", "screen", "overlay",
    "darken", "lighten", "color_dodge", "color_burn",
    "hard_light", "soft_light", "difference", "exclusion",
]


@dataclass
class Preset:
    name: str = "Untitled"
    type: str = "text"                    # "text" | "image"
    text: str = "Watermark"
    font_family: str = "Sans Serif"
    font_size: int = 48
    bold: bool = False
    italic: bool = False
    underline: bool = False
    strikethrough: bool = False
    line_spacing: float = 100.0           # percent
    text_color: str = "#ffffff"
    outline_enabled: bool = False
    outline_width: float = 2.0
    outline_color: str = "#000000"

    image_file: Optional[str] = None

    size_percent: float = 12.0
    opacity: float = 100.0
    blend_mode: str = "normal"
    padding: float = 0.0
    h_offset: float = 50.0                # 0–100
    v_offset: float = 50.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "Preset":
        if not data:
            return cls()
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        p = cls(**filtered)
        return p.normalized()

    def normalized(self) -> "Preset":
        self.size_percent = max(1.0, min(100.0, float(self.size_percent)))
        self.opacity = max(0.0, min(100.0, float(self.opacity)))
        self.padding = max(0.0, min(25.0, float(self.padding)))
        self.h_offset = max(0.0, min(100.0, float(self.h_offset)))
        self.v_offset = max(0.0, min(100.0, float(self.v_offset)))
        self.line_spacing = max(50.0, min(300.0, float(self.line_spacing)))
        self.font_size = max(6, min(200, int(self.font_size)))
        self.outline_width = max(0.1, min(20.0, float(self.outline_width)))
        if self.blend_mode not in SUPPORTED_BLEND_MODES:
            self.blend_mode = "normal"
        if self.type not in ("text", "image"):
            self.type = "text"
        return self

    def watermark_key(self) -> tuple:
        """Key for caching the rendered watermark (excludes position)."""
        return (
            self.type, self.text, self.font_family, self.font_size,
            self.bold, self.italic, self.underline, self.strikethrough,
            self.line_spacing, self.text_color, self.outline_enabled,
            self.outline_width, self.outline_color, self.image_file,
            self.size_percent, self.opacity,
        )
