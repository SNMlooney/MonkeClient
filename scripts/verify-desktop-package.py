#!/usr/bin/env python3
"""Check package hashes, native binary identity and bundled corresponding source.

Reads archives directly without extracting or executing their contents.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import struct
import tarfile
import zipfile

PRIVATE = {'auth.json', 'settings.json', 'user_data.db', 'credentials.json', '.git', '.aws', '.codex', '.agents'}


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        result.update(chunk)
    return result.hexdigest()


def safe_path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or any(part in PRIVATE for part in path.parts):
        raise ValueError(f'Unsafe or private archive path: {name}')
    if path.name.startswith('.env') or path.suffix.lower() in {'.key', '.pem', '.p12', '.pfx', '.db'}:
        raise ValueError(f'Credential/runtime archive path: {name}')
    return path


def check_source(stream):
    required = {'Cargo.toml', 'Cargo.lock', 'LICENSE', 'ATTRIBUTION.md'}
    found = set()
    with tarfile.open(fileobj=stream, mode='r|gz') as source:
        for member in source:
            path = safe_path(member.name)
            if not member.isfile():
                raise ValueError(f'Unexpected source archive member: {member.name}')
            if len(path.parts) == 2:
                found.add(path.name)
    if not required.issubset(found):
        raise ValueError('Corresponding source archive is missing build/license files')


def verify(path):
    checksum = path.with_name(path.name + '.sha256').read_text().strip().split('  ', 1)
    with path.open('rb') as stream:
        if len(checksum) != 2 or checksum[1] != path.name or checksum[0] != digest(stream):
            raise ValueError(f'Checksum mismatch: {path.name}')
    if path.name.startswith('MonkeClient-source-'):
        with path.open('rb') as stream:
            check_source(stream)
        print(f'Valid source: {path.name}')
        return
    if path.suffix == '.zip':
        archive = zipfile.ZipFile(path)
        members = archive.infolist()
        for member in members:
            safe_path(member.filename)
            if stat.S_ISLNK(member.external_attr >> 16):
                raise ValueError('Symlink in desktop ZIP')
        names = [m.filename for m in members if not m.is_dir()]
        opening = archive.open
    else:
        archive = tarfile.open(path, 'r:gz')
        members = archive.getmembers()
        for member in members:
            safe_path(member.name)
            if not (member.isfile() or member.isdir()):
                raise ValueError('Link or special file in desktop archive')
        names = [m.name for m in members if m.isfile()]
        opening = archive.extractfile
    try:
        if len(names) != len(set(names)):
            raise ValueError('Duplicate file names in archive')
        manifests = [name for name in names if name.endswith('/BUILD-INFO.json')]
        if len(manifests) != 1:
            raise ValueError('Expected exactly one build manifest')
        manifest = manifests[0]
        root = str(PurePosixPath(manifest).parent)
        with opening(manifest) as stream:
            info = json.load(stream)
        if any(not name.startswith(root + '/') for name in names):
            raise ValueError('Archive members escaped the package root')
        for name in ['LICENSE', 'ATTRIBUTION.md', 'READ-ME.txt']:
            if f'{root}/{name}' not in names:
                raise ValueError(f'Missing package documentation: {name}')
        platform = info['platform']
        binary = root + {'linux': '/MonkeClient', 'windows': '/MonkeClient.exe', 'macos': '/MonkeClient.app/Contents/MacOS/monkeclient'}[platform]
        with opening(binary) as stream:
            if digest(stream) != info['binary_sha256']:
                raise ValueError('Native executable does not match its manifest')
        with opening(binary) as stream:
            header = stream.read(64)
            if platform == 'linux':
                machine = {62: 'x86_64', 183: 'aarch64'}.get(struct.unpack_from('<H', header, 18)[0])
                valid = header.startswith(b'\x7fELF')
            elif platform == 'windows':
                stream.seek(struct.unpack_from('<I', header, 60)[0])
                pe = stream.read(6)
                machine = {0x8664: 'x86_64', 0xAA64: 'aarch64'}.get(struct.unpack_from('<H', pe, 4)[0])
                valid = header.startswith(b'MZ') and pe[:4] == b'PE\0\0'
            else:
                machine = {0x01000007: 'x86_64', 0x0100000C: 'aarch64'}.get(struct.unpack_from('<I', header, 4)[0])
                valid = header[:4] == b'\xcf\xfa\xed\xfe'
        if not valid or machine != info['architecture']:
            raise ValueError('Native executable platform/architecture mismatch')
        source = f"{root}/source/{info['source_archive']}"
        with opening(source) as stream:
            if digest(stream) != info['source_sha256']:
                raise ValueError('Bundled source does not match its manifest')
        with opening(source) as stream:
            check_source(stream)
        if platform == 'macos' and f'{root}/MonkeClient.app/Contents/Info.plist' not in names:
            raise ValueError('Missing macOS bundle metadata')
    finally:
        archive.close()
    print(f'Valid desktop package: {path.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    archives = sorted([*args.directory.glob('*.tar.gz'), *args.directory.glob('*.zip')])
    if not archives:
        parser.error('No desktop/source archives found')
    for archive in archives:
        verify(archive)


if __name__ == '__main__':
    main()
