#!/usr/bin/env python3
"""Create updater-compatible Minisign envelopes using OpenSSL's Ed25519 primitive.

Private PEMs belong outside the checkout. Neither keys nor signatures are logged.
The updater independently verifies these envelopes with minisign-verify.
"""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


def openssl(*args):
    return subprocess.check_output(["openssl", *map(str, args)], stderr=subprocess.PIPE)


def public_key(key):
    der = openssl("pkey", "-in", key, "-pubout", "-outform", "DER")
    # RFC 8410 SubjectPublicKeyInfo for Ed25519, no parameters.
    if len(der) != 44 or der[:12] != bytes.fromhex("302a300506032b6570032100"):
        raise ValueError("An Ed25519 key is required")
    raw = der[12:]
    key_id = hashlib.sha256(raw).digest()[:8]
    return "untrusted comment: MonkeClient update public key\n" + base64.b64encode(b"Ed" + key_id + raw).decode() + "\n", key_id


def sign(key, payload):
    public, key_id = public_key(key)
    with tempfile.TemporaryDirectory(prefix="monke-sign-") as temporary:
        path = Path(temporary) / "message"
        path.write_bytes(hashlib.blake2b(payload).digest())
        signature = openssl("pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", path)
        comment = b"MonkeClient release"
        path.write_bytes(signature + comment)
        global_signature = openssl("pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", path)
    envelope = "\n".join([
        "untrusted comment: signature from MonkeClient release key",
        base64.b64encode(b"ED" + key_id + signature).decode(),
        "trusted comment: " + comment.decode(),
        base64.b64encode(global_signature).decode(), "",
    ])
    return public, base64.b64encode(envelope.encode()).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["keygen", "sign"])
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--public", type=Path, required=True)
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.command == "keygen":
        if args.key.exists() or args.public.exists():
            parser.error("Refusing to overwrite a release key")
        args.key.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Reserve the key with private permissions before invoking OpenSSL.
        fd = os.open(args.key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        openssl("genpkey", "-algorithm", "ED25519", "-out", args.key)
        args.public.write_text(base64.b64encode(public_key(args.key)[0].encode()).decode() + "\n")
    else:
        if not args.file:
            parser.error("--file is required for signing")
        public, signature = sign(args.key, args.file.read_bytes())
        if base64.b64decode(args.public.read_text().strip(), validate=True).decode() != public:
            parser.error("Signing key does not match the public key embedded in the launcher")
        args.file.with_name(args.file.name + ".sig").write_text(signature + "\n")


if __name__ == "__main__":
    main()
