#!/usr/bin/env python3
"""Exercise release publication with disposable keys and a fake GitHub CLI."""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "scripts").mkdir()
        (self.root / "distribution").mkdir()
        shutil.copy(ROOT / "scripts/sign-update.py", self.root / "scripts/sign-update.py")
        self.version = "0.2.0-alpha"
        (self.root / "Cargo.toml").write_text('[workspace.package]\nversion = "' + self.version + '"\n')
        self.key = self.root / "private.pem"
        signer = load("sign-update")
        signer.openssl("genpkey", "-algorithm", "ED25519", "-out", self.key)
        public = signer.public_key(self.key)[0]
        (self.root / "distribution/update-public-key.txt").write_text(base64.b64encode(public.encode()).decode())
        self.assets = self.root / "assets"
        self.assets.mkdir()
        self.names = [f"MonkeClient-{self.version}-{suffix}" for suffix in (
            "windows-x86_64-setup.exe", "windows-x86_64.zip", "linux-x86_64.AppImage",
            "linux-x86_64.tar.gz", "macos-x86_64.zip", "macos-aarch64.zip")]
        self.names.append(f"MonkeClient-source-{self.version}.tar.gz")
        for name in self.names:
            path = self.assets / name
            path.write_bytes(b"MZ disposable release fixture")
            path.with_name(name + ".sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + name)
        self.module = load("publish-release")
        self.module.ROOT = self.root
        self.calls = []
        self.env = {
            "GITHUB_REPOSITORY": "SNMlooney/MonkeClient",
            "GITHUB_REF": "refs/tags/v" + self.version,
            "GITHUB_SHA": "a" * 40,
            "MONKECLIENT_UPDATE_KEY": self.key.read_text(),
        }

    def run_publish(self, fail_upload=False):
        def fake_gh(*args):
            self.calls.append(args)
            if fail_upload and args[:3] == ("release", "create", "v" + self.version):
                raise RuntimeError("simulated failed asset upload")
        class Success:
            returncode = 0
        real_run = self.module.subprocess.run
        def fake_run(command, *args, **kwargs):
            if command[0] == "gh":
                return Success()
            return real_run(command, *args, **kwargs)
        with patch.dict(os.environ, self.env), patch("sys.argv", ["publish-release.py", str(self.assets)]), \
                patch.object(self.module, "gh", fake_gh), \
                patch.object(self.module.subprocess, "run", side_effect=fake_run), \
                contextlib.redirect_stderr(io.StringIO()):
            self.module.main()

    def test_complete_release_precedes_channel_and_contains_all_assets(self):
        self.run_publish()
        create, publish, upload = self.calls
        self.assertEqual(create[:3], ("release", "create", "v" + self.version))
        self.assertIn("--draft", create)
        for name in self.names:
            self.assertIn(str(self.assets / name), create)
        self.assertEqual(publish[:3], ("release", "edit", "v" + self.version))
        self.assertEqual(upload[:3], ("release", "upload", "monkeclient-updates"))
        manifest = json.loads((self.assets / "latest.json").read_text())
        platform = manifest["platforms"]["windows-x86_64"]
        self.assertIn("/v" + self.version + "/", platform["url"])
        self.assertEqual(platform["format"], "nsis")
        self.assertEqual(platform["signature"], (self.assets / (self.names[0] + ".sig")).read_text().strip())

    def test_missing_mac_prevents_publication(self):
        (self.assets / self.names[-2]).unlink()
        with self.assertRaises(SystemExit):
            self.run_publish()
        self.assertEqual(self.calls, [])

    def test_corrupt_payload_prevents_publication(self):
        (self.assets / self.names[0]).write_bytes(b"changed")
        with self.assertRaises(SystemExit):
            self.run_publish()
        self.assertEqual(self.calls, [])

    def test_wrong_release_key_prevents_publication(self):
        other_key = self.root / "other.pem"
        load("sign-update").openssl("genpkey", "-algorithm", "ED25519", "-out", other_key)
        self.env["MONKECLIENT_UPDATE_KEY"] = other_key.read_text()
        with self.assertRaises(SystemExit):
            self.run_publish()
        self.assertEqual(self.calls, [])

    def test_wrong_owner_or_tag_prevents_publication(self):
        for field, value in [("GITHUB_REPOSITORY", "other/fork"), ("GITHUB_REF", "refs/tags/v9.0.0")]:
            with self.subTest(field=field):
                old = self.env[field]
                self.env[field] = value
                with self.assertRaises(SystemExit):
                    self.run_publish()
                self.env[field] = old
        self.assertEqual(self.calls, [])

    def test_failed_asset_upload_cannot_advance_channel(self):
        with self.assertRaises(RuntimeError):
            self.run_publish(fail_upload=True)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse((self.assets / "latest.json").exists())


if __name__ == "__main__":
    unittest.main()
