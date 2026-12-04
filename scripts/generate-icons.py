#!/usr/bin/env python3
"""Reproduce launcher icons from the supplied transparent PNG. Requires Pillow."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "packages/oneclient_app"
SOURCE = BASE / "assets/monke-icon.png"


def main():
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Missing Pillow. Install it in a user-controlled virtual environment to regenerate icons.")
    with Image.open(SOURCE) as source:
        image = source.convert("RGBA")
        for name, size in [("32x32.png", 32), ("64x64.png", 64), ("128x128.png", 128),
                           ("128x128@2x.png", 256), ("512x512.png", 512), ("icon.png", 1024),
                           ("tray.png", 64), ("StoreLogo.png", 128)]:
            image.resize((size, size), Image.Resampling.LANCZOS).save(BASE / "icons" / name)
        image.save(BASE / "icons/icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        image.save(BASE / "icons/icon.icns")
    print("Regenerated launcher icons from assets/monke-icon.png")


if __name__ == "__main__":
    main()
