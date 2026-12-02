#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
for tool in git tar python3 sha256sum; do require_command "$tool"; done
mkdir -p target/dist
version="$(python3 -c 'import tomllib; print(tomllib.load(open("Cargo.toml", "rb"))["workspace"]["package"]["version"])')"
manifest="$(mktemp "$MONKE_ROOT/target/dist/source-files.XXXXXXXX")"
# Only explicit project source/doc/build locations are eligible. Private tool,
# account, environment and runtime directories are never traversed or archived.
git ls-files -z --cached --others --exclude-standard -- \
  .cargo .github .sqlx packages distribution scripts docs \
  Cargo.toml Cargo.lock LICENSE ATTRIBUTION.md README.md CONTRIBUTING.md SECURITY.md \
  CHANGELOG.md DEVELOPMENT_PLAN.md DEVELOPMENT_REPORT.md PROGRESS.md \
  CODE_OF_CONDUCT.md .gitignore .gitattributes .editorconfig knope.toml crowdin.yml \
  > "$manifest.raw"
python3 - "$manifest.raw" "$manifest" <<'PY'
from pathlib import Path
import sys
paths = set()
for entry in Path(sys.argv[1]).read_bytes().split(b'\0'):
    if not entry:
        continue
    path = Path(entry.decode())
    if not path.exists():
        continue  # formerly tracked files moved into the upstream audit archive
    if path.is_absolute() or '..' in path.parts or path.is_symlink():
        raise SystemExit(f'Refusing non-regular source path: {path}')
    if path.is_file():
        # Upstream tracks an empty/comment-only DB .env placeholder. It is
        # unnecessary for compilation and must not turn into a credential leak.
        if path.name.startswith('.env') and all(not line.strip() or line.lstrip().startswith('#') for line in path.read_text().splitlines()):
            continue
        if path.suffix.lower() in {'.key', '.pem', '.p12', '.pfx'} or path.name.startswith('.env'):
            raise SystemExit(f'Refusing credential-like source filename: {path}')
        paths.add(path.as_posix())
Path(sys.argv[2]).write_bytes(b''.join(p.encode() + b'\0' for p in sorted(paths)))
print(f'Packaging {len(paths)} project source, asset and documentation files')
PY
archive="target/dist/MonkeClient-source-${version}.tar.gz"
tar --null --files-from="$manifest" --owner=0 --group=0 --numeric-owner -czf "$archive"
sha256sum "$archive" > "$archive.sha256"
echo "Source archive: $MONKE_ROOT/$archive"
echo "Exact file manifest: $manifest"
