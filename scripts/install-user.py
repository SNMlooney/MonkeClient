#!/usr/bin/env python3
"""Install the verified debug alpha for the current user, without root."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile


def main():
    root = Path(__file__).resolve().parent.parent
    source = root / 'target/debug/oneclient_app'
    if not source.is_file():
        raise SystemExit('Build first: ./scripts/build-linux.sh --debug')
    home = Path.home()
    app = home / '.local/share/monkeclient'
    launcher = home / '.local/bin/monkeclient'
    desktop = home / '.local/share/applications/com.monkeclient.launcher.desktop'
    icon = home / '.local/share/icons/hicolor/128x128/apps/com.monkeclient.launcher.png'
    marker = app / 'installation.json'
    if not marker.exists() and any(p.exists() or p.is_symlink() for p in [app, launcher, desktop, icon]):
        raise SystemExit('Existing unmanaged MonkeClient files found; refusing to overwrite them.')
    for folder in [app, launcher.parent, desktop.parent, icon.parent]:
        folder.mkdir(parents=True, exist_ok=True)
    # Stage the executable so an interrupted copy cannot publish a partial app.
    fd, temporary = tempfile.mkstemp(prefix='.monkeclient-install-', dir=app)
    os.close(fd)
    temporary = Path(temporary)
    try:
        shutil.copyfile(source, temporary)
        if shutil.which('strip'):
            subprocess.run(['strip', '--strip-debug', str(temporary)], check=True)
        temporary.chmod(0o755)
        os.replace(temporary, app / 'monkeclient')
    finally:
        temporary.unlink(missing_ok=True)
    for name in ['LICENSE', 'ATTRIBUTION.md', 'README.md']:
        shutil.copyfile(root / name, app / name)
    shutil.copyfile(root / 'packages/oneclient_app/icons/128x128.png', icon)
    launcher.write_text('#!/bin/sh\nexec "$HOME/.local/share/monkeclient/monkeclient" "$@"\n')
    launcher.chmod(0o755)
    # Desktop launchers do not inherit a terminal PATH. Use an absolute path.
    executable = str(app / 'monkeclient').replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%')
    entry = (root / 'distribution/linux/com.monkeclient.launcher.desktop').read_text()
    entry = entry.replace('Exec=monkeclient %u', f'Exec="{executable}" %u')
    entry = entry.replace('x-scheme-handler/monkeclient;', 'x-scheme-handler/monkeclient-dev;')
    desktop.write_text(entry)
    desktop.chmod(0o644)
    if shutil.which('desktop-file-validate'):
        subprocess.run(['desktop-file-validate', str(desktop)], check=True)
    marker.write_text(json.dumps({'product': 'MonkeClient', 'version': '0.1.0-alpha',
                                  'profile': 'debug', 'executable': str(app / 'monkeclient')}, indent=2) + '\n')
    if shutil.which('update-desktop-database'):
        subprocess.run(['update-desktop-database', str(desktop.parent)], check=True)
    if shutil.which('kbuildsycoca6'):
        subprocess.run(['kbuildsycoca6', '--noincremental'], check=True)
    print(f'Installed: {app / "monkeclient"}')
    print('Open MonkeClient from the KDE application menu.')


if __name__ == '__main__':
    main()
