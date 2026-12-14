#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the uncompressed payload of an APK with the six shipped 0.1.4 entries."""
import argparse
import hashlib
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    args = parser.parse_args()
    expected = {}
    manifest = Path(__file__).with_name("payload.sha256")
    for line in manifest.read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    with zipfile.ZipFile(args.apk) as apk:
        names = [name for name in apk.namelist() if not name.startswith("META-INF/")]
        if sorted(names) != sorted(expected):
            raise SystemExit("APK payload entry list differs from 0.1.4")
        for name, digest in expected.items():
            if hashlib.sha256(apk.read(name)).hexdigest() != digest:
                raise SystemExit(f"Payload SHA-256 differs for {name}")
    print(f"All {len(expected)} APK payload entries match the 0.1.4 release.")


if __name__ == "__main__":
    main()
