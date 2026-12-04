#!/usr/bin/env python3
"""Publish native CI artifacts, then advance the signed Windows update channel."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "SNMlooney/MonkeClient"


def gh(*args):
    return subprocess.run(["gh", *args, "--repo", REPOSITORY], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if os.environ.get("GITHUB_REPOSITORY") != REPOSITORY:
        parser.error("Publishing is restricted to the MonkeClient owner repository")
    version = tomllib.loads((ROOT / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    tag = "v" + version
    if os.environ.get("GITHUB_REF") != "refs/tags/" + tag:
        parser.error("Release tag must match Cargo.toml")
    directory = args.directory.resolve()
    names = [f"MonkeClient-{version}-windows-x86_64-setup.exe",
             f"MonkeClient-{version}-windows-x86_64.zip",
             f"MonkeClient-{version}-linux-x86_64.AppImage",
             f"MonkeClient-{version}-linux-x86_64.tar.gz",
             f"MonkeClient-{version}-macos-x86_64.zip",
             f"MonkeClient-{version}-macos-aarch64.zip",
             f"MonkeClient-source-{version}.tar.gz"]
    files = [directory / name for name in names]
    for path in files:
        if not path.is_file():
            parser.error("Missing release asset: " + path.name)
        checksum = path.with_name(path.name + ".sha256")
        if not checksum.is_file() or checksum.read_text().split()[0] != hashlib.sha256(path.read_bytes()).hexdigest():
            parser.error("Missing or incorrect checksum: " + path.name)
    # Fail closed on a missing or wrong signing secret, before creating a release.
    spec = importlib.util.spec_from_file_location("sign_update", ROOT / "scripts/sign-update.py")
    signer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(signer)
    with tempfile.TemporaryDirectory(prefix="monke-release-key-") as temporary:
        key = Path(temporary) / "key.pem"
        descriptor = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as output:
            output.write(os.environ.pop("MONKECLIENT_UPDATE_KEY"))
        public, signature = signer.sign(key, files[0].read_bytes())
        expected = base64.b64decode((ROOT / "distribution/update-public-key.txt").read_text().strip()).decode()
        if public != expected:
            parser.error("Release secret does not match embedded update key")
    signature_file = files[0].with_name(files[0].name + ".sig")
    signature_file.write_text(signature + "\n")
    notes = directory / "release-notes.md"
    notes.write_text(f"MonkeClient {version}\n\nWindows: download the `-setup.exe` installer. New Windows installations enable signed automatic updates; existing update preferences are preserved.\n\nLinux x64: make the AppImage executable, then open it. Built on Ubuntu 24.04 (glibc 2.39 or newer); older distributions may be incompatible. Mac: choose the Intel x86_64 or Apple Silicon aarch64 ZIP and open MonkeClient.app. Mac builds are ad-hoc signed, without Apple notarization. Windows has no Authenticode certificate, so Windows may show a publisher warning.\n\nThe exact corresponding project source, GPL license and attribution are included. Live login, chat and gameplay still need testing on the intended computers. Polyfrost community remains a labeled third-party service.\n")
    assets = [str(p) for p in files] + [str(p) + ".sha256" for p in files] + [str(signature_file)]
    # Draft first: no release becomes visible with only some uploaded files.
    gh("release", "create", tag, "--verify-tag", "--draft", "--title", "MonkeClient " + version,
       "--notes-file", str(notes), *assets)
    gh("release", "edit", tag, "--draft=false", "--prerelease", "--latest=false")
    manifest = directory / "latest.json"
    manifest.write_text(json.dumps({
        "version": version, "notes": "MonkeClient signed Windows update",
        "pub_date": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "platforms": {"windows-x86_64": {
            "signature": signature,
            "url": f"https://github.com/{REPOSITORY}/releases/download/{tag}/{files[0].name}",
            "format": "nsis",
        }},
    }, indent=2) + "\n")
    channel = subprocess.run(["gh", "release", "view", "monkeclient-updates", "--repo", REPOSITORY],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if channel.returncode:
        gh("release", "create", "monkeclient-updates", "--target", os.environ["GITHUB_SHA"],
           "--title", "MonkeClient update channel", "--prerelease", "--latest=false",
           "--notes", "Signed Windows update metadata. Download installers from a versioned release.")
    # Advance only after the complete versioned release is published successfully.
    gh("release", "upload", "monkeclient-updates", str(manifest), "--clobber")


if __name__ == "__main__":
    main()
