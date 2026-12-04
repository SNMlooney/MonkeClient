#!/usr/bin/env python3
"""Create portable desktop test packages with matching source and SHA256 files.

Run on each native build host after cargo build --release --target <triple>.
This script never publishes, signs, installs or copies launcher account data.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import struct
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SOURCE_PATHS = [
    '.cargo', '.github', '.sqlx', 'packages', 'distribution', 'scripts', 'docs',
    'Cargo.toml', 'Cargo.lock', 'LICENSE', 'ATTRIBUTION.md', 'README.md',
    'CONTRIBUTING.md', 'SECURITY.md', 'CHANGELOG.md', 'DEVELOPMENT_PLAN.md',
    'DEVELOPMENT_REPORT.md', 'PROGRESS.md', 'CODE_OF_CONDUCT.md',
    '.gitignore', '.gitattributes', '.editorconfig', 'knope.toml', 'crowdin.yml',
]
PRIVATE_NAMES = {'auth.json', 'settings.json', 'user_data.db', 'credentials.json'}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checksum(path):
    path.with_name(path.name + '.sha256').write_text(f'{digest(path)}  {path.name}\n')


def source_files(root):
    listed = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', *SOURCE_PATHS], cwd=root,
    )
    result = set()
    for entry in listed.split(b'\0'):
        if not entry:
            continue
        relative = PurePosixPath(entry.decode('utf-8'))
        path = root.joinpath(*relative.parts)
        if relative.is_absolute() or '..' in relative.parts or path.is_symlink():
            raise ValueError(f'Refusing unsafe source path: {relative}')
        if not path.exists():
            continue
        if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f'Refusing non-regular source path: {relative}')
        if path.name.startswith('.env'):
            if all(not line.strip() or line.lstrip().startswith('#') for line in path.read_text().splitlines()):
                continue
            raise ValueError(f'Refusing environment file: {relative}')
        if path.name in PRIVATE_NAMES or path.suffix.lower() in {'.key', '.pem', '.p12', '.pfx', '.db'}:
            raise ValueError(f'Refusing private/runtime source file: {relative}')
        result.add(relative.as_posix())
    return sorted(result)


def make_source(root, output, version):
    paths = source_files(root)
    if not {'Cargo.toml', 'Cargo.lock', 'LICENSE', 'ATTRIBUTION.md'}.issubset(paths):
        raise ValueError('Source archive is missing required build/license files')
    archive = output / f'MonkeClient-source-{version}.tar.gz'
    with archive.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode='w') as tar:
            for relative in paths:
                path = root / relative
                info = tar.gettarinfo(str(path), arcname=f'MonkeClient-source-{version}/{relative}')
                info.uid = info.gid = info.mtime = 0
                info.uname = info.gname = ''
                info.mode = 0o755 if path.suffix in {'.sh', '.py'} else 0o644
                with path.open('rb') as stream:
                    tar.addfile(info, stream)
    checksum(archive)
    return archive


def binary_kind(path):
    with path.open('rb') as stream:
        header = stream.read(64)
        if header.startswith(b'\x7fELF') and len(header) >= 20 and header[4:6] == b'\x02\x01':
            machine = struct.unpack_from('<H', header, 18)[0]
            return 'linux', {62: 'x86_64', 183: 'aarch64'}.get(machine)
        if header.startswith(b'MZ') and len(header) == 64:
            stream.seek(struct.unpack_from('<I', header, 60)[0])
            pe = stream.read(6)
            if pe[:4] == b'PE\0\0':
                return 'windows', {0x8664: 'x86_64', 0xAA64: 'aarch64'}.get(struct.unpack_from('<H', pe, 4)[0])
        if header[:4] == b'\xcf\xfa\xed\xfe':
            cpu = struct.unpack_from('<I', header, 4)[0]
            return 'macos', {0x01000007: 'x86_64', 0x0100000C: 'aarch64'}.get(cpu)
    raise ValueError('Input is not a supported native desktop executable')


def zip_tree(folder, archive):
    # Store Unix executable permissions so macOS .app executables survive unzip.
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
        for path in sorted(folder.rglob('*')):
            if path.is_file():
                info = zipfile.ZipInfo(path.relative_to(folder.parent).as_posix(), (2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (0o100000 | (0o755 if os.access(path, os.X_OK) else 0o644)) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with path.open('rb') as source, zipped.open(info, 'w', force_zip64=True) as target:
                    shutil.copyfileobj(source, target)


def readme(platform, profile):
    launch = {'windows': 'Extract the whole ZIP, then open MonkeClient.exe.',
              'linux': 'Extract the archive, then run ./MonkeClient inside its folder.',
              'macos': 'Extract the ZIP, then open MonkeClient.app. This test build is unsigned; macOS may require confirmation.'}[platform]
    return f'''MonkeClient {profile} test build

{launch}

Sign in with your own Microsoft account. Enter the code from MonkeClient on the Microsoft page that opens. Each player needs their own Minecraft Java entitlement.

Chat and adding friends
Open Polyfrost community. Both people should sign in and explicitly accept that third-party service's terms/privacy documents. Add the other person's current Minecraft JAVA profile name (not their Xbox gamertag or email). The recipient accepts under Friends / Requests. Open their chat to send a message. Service restrictions remain controlled by Polyfrost.

This is a release candidate for testing. Successful compilation does not verify live login, chat delivery or gameplay on your computer. Windows releases use signed automatic updates; existing update preferences are preserved. Linux and macOS use manual downloads. Linux archives require compatible host graphics/system libraries; they are not universal AppImages. No account files, game worlds, passwords or settings are bundled.

LICENSE and ATTRIBUTION.md preserve GPL and upstream credits. The exact corresponding project source is included in the source/ folder. BUILD-INFO.json identifies the binary and source hashes. SHA256 files detect accidental corruption. Published Windows installers additionally have a separate updater signature; this is not an Authenticode certificate.
'''


def package(binary, platform, arch, profile, output, root=ROOT):
    version = tomllib.loads((root / 'Cargo.toml').read_text())['workspace']['package']['version']
    if binary_kind(binary) != (platform, arch):
        raise ValueError('Executable OS/architecture does not match the requested package')
    output.mkdir(parents=True, exist_ok=True)
    source = make_source(root, output, version)
    suffix = '-debug' if profile == 'debug' else ''
    name = f'MonkeClient-{version}-{platform}-{arch}{suffix}'
    with tempfile.TemporaryDirectory(prefix='monke-package-', dir=output) as temporary:
        folder = Path(temporary) / name
        folder.mkdir()
        if platform == 'macos':
            contents = folder / 'MonkeClient.app/Contents'
            executable = contents / 'MacOS/monkeclient'
            resources = contents / 'Resources'
            resources.mkdir(parents=True)
            plist = plistlib.loads((root / 'packages/oneclient_app/distribution/Info.plist').read_bytes())
            plist.update(CFBundleExecutable='monkeclient', CFBundleIdentifier='com.monkeclient.launcher',
                         CFBundleName='MonkeClient', CFBundleDisplayName='MonkeClient', CFBundlePackageType='APPL',
                         CFBundleShortVersionString=version.split('-')[0], CFBundleVersion=version.split('-')[0],
                         CFBundleURLTypes=[{'CFBundleURLName': 'MonkeClient', 'CFBundleURLSchemes': [
                             'monkeclient-dev' if profile == 'debug' else 'monkeclient']}])
            (contents / 'Info.plist').write_bytes(plistlib.dumps(plist))
            shutil.copyfile(root / 'packages/oneclient_app/icons/icon.icns', resources / 'icon.icns')
        else:
            executable = folder / ('MonkeClient.exe' if platform == 'windows' else 'MonkeClient')
        executable.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(binary, executable)
        executable.chmod(0o755)
        if platform == 'macos':
            if not shutil.which('codesign'):
                raise ValueError('Package macOS builds on a Mac with codesign installed')
            app = folder / 'MonkeClient.app'
            subprocess.run(['codesign', '--force', '--sign', '-', '--timestamp=none', str(app)], check=True)
            subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)
        if platform == 'linux' and profile == 'debug' and shutil.which('strip'):
            subprocess.run(['strip', '--strip-debug', str(executable)], check=True)
        for file in ['LICENSE', 'ATTRIBUTION.md']:
            shutil.copyfile(root / file, folder / file)
        (folder / 'READ-ME.txt').write_text(readme(platform, profile), encoding='utf-8')
        (folder / 'source').mkdir()
        shutil.copyfile(source, folder / 'source' / source.name)
        shutil.copyfile(source.with_name(source.name + '.sha256'), folder / 'source' / (source.name + '.sha256'))
        (folder / 'icons').mkdir()
        shutil.copyfile(root / 'packages/oneclient_app/icons/128x128.png', folder / 'icons/monkeclient.png')
        info = dict(product='MonkeClient', version=version, platform=platform, architecture=arch, profile=profile,
                    commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
                    dirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=root)),
                    binary_sha256=digest(executable), source_sha256=digest(source),
                    source_archive=source.name,
                    lto=os.environ.get('CARGO_PROFILE_RELEASE_LTO', 'workspace default'),
                    codegen_units=os.environ.get('CARGO_PROFILE_RELEASE_CODEGEN_UNITS', 'workspace default'),
                    status='test candidate; live service/gameplay verification required')
        (folder / 'BUILD-INFO.json').write_text(json.dumps(info, indent=2) + '\n')
        if platform == 'linux':
            archive = output / (name + '.tar.gz')
            def public_metadata(info):
                info.uid = info.gid = info.mtime = 0
                info.uname = info.gname = ''
                return info
            with tarfile.open(archive, 'w:gz') as tar:
                tar.add(folder, arcname=name, filter=public_metadata)
        else:
            archive = output / (name + '.zip')
            zip_tree(folder, archive)
    checksum(archive)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--platform', choices=['linux', 'windows', 'macos'])
    parser.add_argument('--arch', choices=['x86_64', 'aarch64'])
    parser.add_argument('--profile', choices=['release', 'debug'], default='release')
    parser.add_argument('--output', type=Path, default=ROOT / 'target/dist')
    parser.add_argument('--source-only', action='store_true')
    args = parser.parse_args()
    if args.source_only:
        args.output.mkdir(parents=True, exist_ok=True)
        version = tomllib.loads((ROOT / 'Cargo.toml').read_text())['workspace']['package']['version']
        archive = make_source(ROOT, args.output, version)
    else:
        if not all([args.binary, args.platform, args.arch]):
            parser.error('--binary, --platform and --arch are required for a desktop package')
        archive = package(args.binary.resolve(), args.platform, args.arch, args.profile, args.output.resolve())
    print(archive)


if __name__ == '__main__':
    main()
