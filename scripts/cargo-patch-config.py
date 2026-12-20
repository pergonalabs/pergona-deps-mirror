#!/usr/bin/env python3
"""Unpack the mirrored midnight-* crates and write a Cargo config that patches crates.io with them.

Use when crates.io no longer serves a midnight-* crate that a Pergona workspace locks:

    python3 scripts/cargo-patch-config.py /path/to/unpack > /tmp/pergona-crates.toml
    cargo --config /tmp/pergona-crates.toml build ...

Every version in crates/ gets its own patch entry (renamed with `package =`), so workspaces that
lock two versions of one crate, such as ledger 8 and 9, are covered.
"""
import pathlib
import re
import sys
import tarfile

root = pathlib.Path(__file__).resolve().parent.parent
dest = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else root / "unpacked").resolve()
dest.mkdir(parents=True, exist_ok=True)

lines = ["[patch.crates-io]"]
for crate in sorted((root / "crates").glob("*.crate")):
    name, version = re.fullmatch(r"(.+)-(\d+\.\d+\.\d+.*)\.crate", crate.name).groups()
    with tarfile.open(crate) as tar:
        tar.extractall(dest, filter="data")
    key = f"{name}-v{version.replace('.', '-')}"
    lines.append(f'{key} = {{ path = "{dest / f"{name}-{version}"}", package = "{name}" }}')

print("\n".join(lines))
