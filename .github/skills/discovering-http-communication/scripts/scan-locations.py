#!/usr/bin/env python3
"""Run installed HTTP inventory scanners and print only repository locations."""

import argparse
from pathlib import Path
import re
import subprocess
import sys


LOCATION = re.compile(r"^\s*(.+?):([1-9][0-9]*)(?::|[ \t]+)")


def scan(repo, scanner, arguments):
    locations = set()
    with subprocess.Popen(
        ["bash", str(scanner), *arguments], cwd=repo,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        encoding="utf-8", errors="replace",
    ) as process:
        for line in process.stdout:
            match = LOCATION.match(line)
            if not match:
                continue
            path = Path(match[1])
            try:
                relative = (repo / path).resolve(strict=True).relative_to(repo)
            except (OSError, RuntimeError, ValueError):
                continue
            if (repo / relative).is_file():
                locations.add((relative.as_posix(), int(match[2])))
        if process.wait():
            raise RuntimeError("scanner exited unsuccessfully")
    return sorted(locations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--https-scanner", required=True, type=Path)
    parser.add_argument("--tls-scanner", type=Path)
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        parser.error("--repo must be a directory")
    scanners = [("HTTPS", args.https_scanner, ["."])]
    if args.tls_scanner:
        scanners.append(("mTLS", args.tls_scanner, ["--repo", "."]))
    failed = False
    for label, script, arguments in scanners:
        try:
            locations = scan(repo, script.resolve(strict=True), arguments)
        except (OSError, RuntimeError, ValueError):
            print(f"{label}: scanner failed. Record a coverage gap.", file=sys.stderr)
            failed = True
            continue
        print(f"{label}: {len(locations)} candidate locations")
        for path, line in locations:
            print(f"{ascii(path)}:{line}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
