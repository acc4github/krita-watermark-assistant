# store.py
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import List, Optional

from .model import Preset


class PresetStore:
    def __init__(self, plugin_dir: Path):
        self.plugin_dir = Path(plugin_dir)
        self.presets_dir = self.plugin_dir / "presets"
        self.images_dir = self.plugin_dir / "images"
        self.presets_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir.mkdir(parents=True, exist_ok=True)

    def list_names(self) -> List[str]:
        return sorted(p.stem for p in self.presets_dir.glob("*.json"))

    def load(self, name: str) -> Optional[Preset]:
        path = self.presets_dir / f"{name}.json"
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return Preset.from_dict(data)
        except (OSError, json.JSONDecodeError):
            return None

    def load_last(self) -> Preset:
        path = self.plugin_dir / "last.json"
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return Preset.from_dict(data)
            except (OSError, json.JSONDecodeError):
                pass
        return Preset()

    def save(self, preset: Preset) -> bool:
        p = preset.normalized()
        name = (p.name or "").strip()
        if not name:
            return False

        if p.type == "image" and p.image_file:
            src = Path(p.image_file)
            if src.is_absolute() and src.is_file():
                dest_name = self._unique_image_name(src.name)
                dest = self.images_dir / dest_name
                try:
                    shutil.copy2(src, dest)
                    p.image_file = dest_name
                except OSError:
                    return False

        path = self.presets_dir / f"{name}.json"
        try:
            path.write_text(json.dumps(p.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
            self.cleanup_unused_images()
            return True
        except OSError:
            return False

    def save_last(self, preset: Preset) -> None:
        path = self.plugin_dir / "last.json"
        try:
            path.write_text(json.dumps(preset.normalized().to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
            self.cleanup_unused_images()
        except OSError:
            pass

    def delete(self, name: str) -> bool:
        path = self.presets_dir / f"{name}.json"
        if not path.is_file():
            return False
        try:
            path.unlink()
            self.cleanup_unused_images()
            return True
        except OSError:
            return False

    def cleanup_unused_images(self) -> None:
        """Delete files in images/ that no preset or last.json references."""
        used = set()
        for name in self.list_names():
            p = self.load(name)
            if p and p.image_file:
                used.add(Path(p.image_file).name)
        last = self.load_last()
        if last.image_file:
            used.add(Path(last.image_file).name)
        if not self.images_dir.is_dir():
            return
        for f in self.images_dir.iterdir():
            if f.is_file() and f.name not in used:
                try:
                    f.unlink()
                except OSError:
                    pass

    def images_dir_path(self) -> Path:
        return self.images_dir

    def _unique_image_name(self, original_name: str) -> str:
        stem = Path(original_name).stem
        suffix = Path(original_name).suffix
        candidate = original_name
        n = 1
        while (self.images_dir / candidate).exists():
            candidate = f"{stem}_{n}{suffix}"
            n += 1
        return candidate
