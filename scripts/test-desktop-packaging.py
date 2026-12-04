#!/usr/bin/env python3
"""Network-free checks for source privacy and archive integrity."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest


def module(filename, name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


packager = module('package-desktop.py', 'monke_packager')
verifier = module('verify-desktop-package.py', 'monke_verifier')


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='monke-package-test-')
        self.root = Path(self.temporary.name) / 'repo'
        self.root.mkdir()
        subprocess.run(['git', 'init', '--quiet', str(self.root)], check=True)
        for name in ['Cargo.toml', 'Cargo.lock', 'LICENSE', 'ATTRIBUTION.md']:
            (self.root / name).write_text('fixture\n')
        (self.root / 'Cargo.toml').write_text('[workspace.package]\nversion = "0.1.0-test"\n')
        self.output = Path(self.temporary.name) / 'output'
        self.output.mkdir()

    def tearDown(self):
        self.temporary.cleanup()

    def test_user_data_outside_source_roots_is_not_bundled(self):
        personal = self.root / '.local/share/MonkeClient/auth.json'
        personal.parent.mkdir(parents=True)
        personal.write_text('private-test-token')
        files = packager.source_files(self.root)
        self.assertNotIn('.local/share/MonkeClient/auth.json', files)
        source = packager.make_source(self.root, self.output, 'test')
        verifier.verify(source)

    def test_accidentally_copied_credentials_inside_source_are_refused(self):
        credentials = self.root / 'packages/example/auth.json'
        credentials.parent.mkdir(parents=True)
        credentials.write_text('private-test-token')
        with self.assertRaisesRegex(ValueError, 'private/runtime'):
            packager.make_source(self.root, self.output, 'test')

    def test_source_symlink_cannot_include_an_external_file(self):
        external = Path(self.temporary.name) / 'external.txt'
        external.write_text('private-test-token')
        link = self.root / 'packages/leak.txt'
        link.parent.mkdir()
        try:
            link.symlink_to(external)
        except OSError:
            self.skipTest('OS does not allow creating symlinks')
        with self.assertRaisesRegex(ValueError, 'unsafe source path'):
            packager.source_files(self.root)

    def test_mutated_archive_fails_checksum_verification(self):
        source = packager.make_source(self.root, self.output, 'test')
        with source.open('ab') as stream:
            stream.write(b'corrupted')
        with self.assertRaisesRegex(ValueError, 'Checksum mismatch'):
            verifier.verify(source)

    def test_environment_secrets_are_refused_but_comment_placeholders_are_omitted(self):
        env = self.root / 'packages/example/.env'
        env.parent.mkdir(parents=True)
        env.write_text('# documentation placeholder\n')
        self.assertNotIn('packages/example/.env', packager.source_files(self.root))
        env.write_text('TEST_SECRET=private-test-token\n')
        with self.assertRaisesRegex(ValueError, 'environment file'):
            packager.source_files(self.root)

    def test_a_linux_binary_cannot_be_mislabeled_as_a_windows_package(self):
        executable = self.root / 'fixture-binary'
        header = bytearray(64)
        header[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<H', header, 18, 62)
        executable.write_bytes(header)
        with self.assertRaisesRegex(ValueError, 'OS/architecture'):
            packager.package(executable, 'windows', 'x86_64', 'release', self.output, root=self.root)


if __name__ == '__main__':
    unittest.main()
