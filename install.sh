#!/bin/sh
set -eu

source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
prefix=${PREFIX:-"$HOME/.local"}

if ! command -v python3 >/dev/null 2>&1; then
    echo 'json-tool requires Python 3.10 or later.' >&2
    exit 1
fi

exec python3 - "$source_dir" "$prefix" <<'PY'
import os
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

if sys.version_info < (3, 10):
    sys.exit("json-tool requires Python 3.10 or later.")

source_dir = Path(sys.argv[1]).resolve()
bin_dir = Path(sys.argv[2]).expanduser().resolve() / "bin"
target = bin_dir / "json-tool"
marker = b"json-tool standalone installation"


def can_replace():
    if target.is_symlink():
        # Migrate the original installation that linked directly to this checkout.
        return target.resolve() == source_dir / "json-tool"
    if not target.exists():
        return True
    if not target.is_file():
        return False
    try:
        with ZipFile(target) as installed:
            return installed.comment == marker
    except BadZipFile:
        return False


def install():
    if not can_replace():
        sys.exit(f"An unrelated entry already exists at {target}. Choose another PREFIX.")
    bin_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".json-tool-install-", dir=bin_dir) as staging:
        executable = Path(staging) / target.name
        executable.write_bytes(b"#!/usr/bin/env python3\n")
        with ZipFile(executable, "a", compression=ZIP_DEFLATED) as archive:
            archive.comment = marker
            for filename, entry in (("json-tool", "__main__.py"), ("json_model.py", "json_model.py")):
                source = (source_dir / filename).read_bytes()
                compile(source, filename, "exec")
                archive.writestr(entry, source)
        executable.chmod(0o755)
        os.replace(executable, target)


try:
    install()
except (OSError, SyntaxError, RuntimeError) as error:
    sys.exit(f"Installation failed: {error}")

print(f"Installed {target}")
if bin_dir in {Path(entry).resolve() for entry in os.get_exec_path()}:
    print("Run json-tool from any directory.")
else:
    print(f"Add {bin_dir} to your PATH or run the installed command by its full path.")
PY
