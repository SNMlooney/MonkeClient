#!/usr/bin/env python3
"""Reproduce MonkeClient icons from the original SVG. Requires rsvg-convert and Pillow."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "packages/oneclient_app"
SOURCE = BASE / "assets/monke-mark.svg"


def main():
    if not shutil.which("rsvg-convert"):
        sys.exit("Missing rsvg-convert (librsvg tooling). Existing checked-in icons can still be built.")
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Missing Pillow. Install it in a user-controlled virtual environment to regenerate icons.")
    for name in ["assets/icons/icon-logo.svg", "assets/icons/pixel/icon-logo.svg"]:
        (BASE / name).write_bytes(SOURCE.read_bytes())
    for name, size in [("32x32.png", 32), ("64x64.png", 64), ("128x128.png", 128),
                       ("128x128@2x.png", 256), ("512x512.png", 512), ("icon.png", 1024),
                       ("tray.png", 64), ("StoreLogo.png", 128)]:
        subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), "-o", str(BASE / "icons" / name), str(SOURCE)], check=True)
    with Image.open(BASE / "icons/icon.png") as image:
        image.save(BASE / "icons/icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        image.save(BASE / "icons/icon.icns")
    print("Regenerated launcher icons from assets/monke-mark.svg")


if __name__ == "__main__":
    main()
