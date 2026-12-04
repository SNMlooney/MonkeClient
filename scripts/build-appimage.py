#!/usr/bin/env python3
"""Bundle a verified native Linux package with linuxdeploy on the Linux runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def download_linuxdeploy(destination):
    api = "https://api.github.com/repos/linuxdeploy/linuxdeploy/releases/tags/continuous"
    request = urllib.request.Request(api, headers={"User-Agent": "MonkeClient-release-builder"})
    with urllib.request.urlopen(request, timeout=60) as response:
        release = json.load(response)
    asset, = [a for a in release["assets"] if a["name"] == "linuxdeploy-x86_64.AppImage"]
    digest = asset.get("digest", "")
    if not digest.startswith("sha256:") or len(digest) != 71:
        raise ValueError("linuxdeploy has no GitHub SHA256 asset digest")
    with urllib.request.urlopen(asset["browser_download_url"], timeout=120) as response:
        with destination.open("wb") as output:
            shutil.copyfileobj(response, output)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != digest[7:]:
        raise ValueError("linuxdeploy download integrity check failed")
    destination.chmod(0o755)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "target/desktop-candidates")
    args = parser.parse_args()
    archive = args.archive.resolve()
    output = args.output.resolve()
    subprocess.run(["python3", ROOT / "scripts/verify-desktop-package.py", archive.parent], check=True)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="monke-appimage-") as temporary:
        stage = Path(temporary)
        with tarfile.open(archive) as package:
            package.extractall(stage / "package", filter="data")
        package, = (stage / "package").iterdir()
        info = json.loads((package / "BUILD-INFO.json").read_text())
        if (info["platform"], info["architecture"]) != ("linux", "x86_64"):
            raise ValueError("Expected a verified Linux x64 package")
        appdir = stage / "AppDir"
        docs = appdir / "usr/share/doc/monkeclient"
        docs.parent.mkdir(parents=True)
        shutil.copytree(package, docs)
        (docs / "MonkeClient").unlink()
        desktop = stage / "monkeclient.desktop"
        desktop.write_text("[Desktop Entry]\nType=Application\nName=MonkeClient\nExec=MonkeClient %u\nIcon=monkeclient\nCategories=Game;\nTerminal=false\nMimeType=x-scheme-handler/monkeclient;\n")
        tool = stage / "linuxdeploy.AppImage"
        download_linuxdeploy(tool)
        result = output / f'MonkeClient-{info["version"]}-linux-x86_64.AppImage'
        env = dict(os.environ, APPIMAGE_EXTRACT_AND_RUN="1", ARCH="x86_64",
                   LDAI_OUTPUT=str(result), LDAI_VERSION=info["version"], LDAI_NO_APPSTREAM="1")
        # Winit loads these at runtime, so ELF dependency scanning alone misses them.
        libraries = subprocess.check_output(["ldconfig", "-p"], text=True)
        runtime_args = []
        for library in ("libxkbcommon.so.0", "libxkbcommon-x11.so.0", "libwayland-client.so.0",
                        "libwayland-cursor.so.0", "libwayland-egl.so.1", "libXcursor.so.1",
                        "libXrandr.so.2", "libXi.so.6", "libX11-xcb.so.1"):
            match = re.search(r"^\s*" + re.escape(library) + r"\s+\([^\n]*x86-64[^\n]*\) => (\S+)$", libraries, re.M)
            if not match:
                raise ValueError("Missing Linux windowing library: " + library)
            runtime_args.extend(["--library", match[1]])
        subprocess.run([tool, "--appdir", appdir, "--executable", package / "MonkeClient",
                        "--desktop-file", desktop, "--icon-file", package / "icons/monkeclient.png",
                        *runtime_args, "--output", "appimage"], cwd=stage, env=env, check=True)
        if not result.is_file() or result.read_bytes()[8:11] != b"AI\x02":
            raise ValueError("linuxdeploy did not create a type-2 AppImage")
        result.chmod(0o755)
        # Extraction smoke test needs neither FUSE nor a graphical session.
        subprocess.run([result, "--appimage-extract"], cwd=stage, stdout=subprocess.DEVNULL, check=True)
        extracted = stage / "squashfs-root"
        if not (extracted / "AppRun").exists():
            raise ValueError("AppImage has no entry point")
        bundled_source, = (extracted / "usr/share/doc/monkeclient/source").glob("*.tar.gz")
        if not bundled_source.is_file():
            raise ValueError("AppImage has no corresponding source")
        result.with_name(result.name + ".sha256").write_text(hashlib.sha256(result.read_bytes()).hexdigest() + "  " + result.name + "\n")
        print(result)


if __name__ == "__main__":
    main()
