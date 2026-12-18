# Watermark Assistant

A Krita Python plugin that adds a watermark as a paint layer from text or an image.

<img width="780" height="895" alt="krita_WVHnd4A8JK" src="https://github.com/user-attachments/assets/54ba8c9a-0b07-49b3-9a65-ea4b85a27bde" />



## Requirements

- Krita 5.x (Python 3)

## Install & Usage

**From zip**

1. In Krita: **Tools → Scripts → Import Python Plugin…** and select the zip.
2. Restart Krita.
3. **Settings → Configure Krita → Python Plugin Manager** → enable **Watermark Assistant**.
4. Restart Krita.
5. Open it from **Tools → Scripts → Watermark…** when you need it.

The zip must contain `watermark_plugin.desktop` and a `watermark_plugin/` folder.

**Manual Installation**

Copy `watermark_plugin.desktop` and the `watermark_plugin/` folder into the `pykrita` directory of your Krita resources folder (**Settings → Manage Resources → Open Resource Folder**).

| OS | Path |
|----|------|
| Windows | `%APPDATA%\krita\pykrita` |
| Linux | `~/.local/share/krita/pykrita` |
| macOS | `~/Library/Application Support/Krita/pykrita` |

Restart Krita and enable the plugin as above.

## Features

- Text or image watermark (images are saved to the plugin folder and automatically deleted when they are no longer used by any preset).
- Size, opacity, padding, blend mode, position
- Text outline, underline, strikethrough
- Live preview (budgeted for responsiveness) and zoom
- Presets

## License

MIT. See [LICENSE](LICENSE).
