#!/usr/bin/env python3
"""Rebuild MonkeClient's own Java 8 branding agent/mod. No third-party JAR is modified.
Requires a JDK (javac supporting --release 8) and fontTools for the vector wordmark.
Ordinary Rust builds use the checked-in outputs and do not need a JDK.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'packages/oneclient_core/game-branding'
OUT = ROOT / 'packages/oneclient_core/assets'


def compiler():
    candidates = [Path(os.environ.get('JAVA_HOME', '/nonexistent')) / 'bin/javac', shutil.which('javac')]
    for profile in ['MonkeClient-dev', 'MonkeClient']:
        candidates += list((Path.home() / f'.local/share/MonkeClient/{profile}/metadata/java').glob('**/bin/javac'))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    raise SystemExit('Set JAVA_HOME to a JDK or pass --javac /path/to/javac')


def wordmark():
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    font = TTFont(ROOT / 'packages/oneclient_app/assets/fonts/Poppins/Poppins-SemiBold.ttf')
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    cursor, paths = 0, []
    for character in 'MonkeClient':
        glyph = glyphs[cmap[ord(character)]]
        pen = SVGPathPen(glyphs)
        glyph.draw(pen)
        paths.append(f'<path transform="translate({cursor},0)" d="{pen.getCommands()}"/>')
        cursor += glyph.width
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{cursor}" height="800" viewBox="0 0 {cursor} 800">'
            f'<g fill="#A879FF" transform="translate(0,760) scale(1,-1)">{"".join(paths)}</g></svg>').encode()


def jar(path, entries):
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, value in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            output.writestr(info, value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--javac')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='monke-branding-build-') as directory:
        classes = Path(directory) / 'classes'
        classes.mkdir()
        sources = sorted([*BASE.glob('src/**/*.java'), *BASE.glob('stubs/**/*.java')])
        subprocess.run([args.javac or compiler(), '--release', '8', '-encoding', 'UTF-8', '-d', str(classes), *map(str, sources)], check=True)
        agent = {'META-INF/MANIFEST.MF': b'Manifest-Version: 1.0\r\nPremain-Class: org.monkeclient.agent.BrandAgent\r\n\r\n'}
        mod = {
            'fabric.mod.json': json.dumps(dict(schemaVersion=1, id='monkeclient_branding', version='1.0.0',
                name='MonkeClient Branding', description='MonkeClient presentation adapter by WOWStudio. PolyPlus online features remain provided by Polyfrost.',
                environment='client', license='GPL-3.0-only', authors=['WOWStudio'], icon='assets/monkeclient/icon.png')).encode(),
            'assets/monkeclient/icon.png': (ROOT/'packages/oneclient_app/assets/monke-icon.png').read_bytes(),
            'assets/monkeclient/wordmark.svg': wordmark(),
        }
        for file in classes.rglob('*.class'):
            name = file.relative_to(classes).as_posix()
            if name.startswith('org/monkeclient/agent/'):
                agent[name] = file.read_bytes()
            elif name.startswith('org/monkeclient/branding/'):
                mod[name] = file.read_bytes()
        # Compile-time Compose type stubs are deliberately excluded.
        for entries in [agent, mod]:
            entries['LICENSE'] = (ROOT/'LICENSE').read_bytes()
            entries['ATTRIBUTION.md'] = (ROOT/'ATTRIBUTION.md').read_bytes()
        jar(OUT/'monke-branding-agent.jar', agent)
        jar(OUT/'monke-branding-mod.jar', mod)
    print('Built own agent + Fabric resource companion, compatible with Java 8+.')


if __name__ == '__main__':
    main()
