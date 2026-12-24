"""Privacy-safe content inventory and verification utilities.

Standard library only. Files are read locally; nothing is uploaded.
Manifests store relative paths, sizes, and SHA-256 digests so a transfer
can be checked at the destination without sharing file contents.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

CHUNK = 1024 * 1024
IGNORED_DIRS = {".git", "__pycache__", ".venv", "node_modules"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(root: Path) -> list[dict]:
    """Return sorted manifest entries for every file under *root*."""
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    entries = []
    for path in sorted(root.rglob("*")):
        if any(part in IGNORED_DIRS for part in path.relative_to(root).parts):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        entries.append({
            "path": path.relative_to(root).as_posix(),
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
            "extension": path.suffix.lower(),
        })
    return entries


def verify(root: Path, entries: list[dict]) -> dict:
    """Compare a manifest against *root*; report missing/changed/extra."""
    current = {e["path"]: e for e in inventory(root)}
    expected = {e["path"]: e for e in entries}
    return {
        "missing": sorted(expected.keys() - current.keys()),
        "extra": sorted(current.keys() - expected.keys()),
        "changed": sorted(
            p for p in expected.keys() & current.keys()
            if expected[p]["sha256"] != current[p]["sha256"]
            or expected[p]["size"] != current[p]["size"]
        ),
        "ok": sorted(
            p for p in expected.keys() & current.keys()
            if expected[p]["sha256"] == current[p]["sha256"]
        ),
    }


def duplicates(entries: list[dict]) -> dict[str, list[str]]:
    """Group paths that share a SHA-256 digest (exact duplicates)."""
    by_hash: dict[str, list[str]] = defaultdict(list)
    for entry in entries:
        by_hash[entry["sha256"]].append(entry["path"])
    return {h: sorted(p) for h, p in sorted(by_hash.items()) if len(p) > 1}


def to_csv(entries: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["path", "size", "sha256", "extension"])
    writer.writeheader()
    writer.writerows(entries)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_inv = sub.add_parser("inventory", help="write a JSON or CSV manifest")
    p_inv.add_argument("root", type=Path)
    p_inv.add_argument("--format", choices=["json", "csv"], default="json")
    p_inv.add_argument("-o", "--output", type=Path)
    p_ver = sub.add_parser("verify", help="verify a folder against a JSON manifest")
    p_ver.add_argument("root", type=Path)
    p_ver.add_argument("manifest", type=Path)
    p_dup = sub.add_parser("duplicates", help="list exact duplicates by hash")
    p_dup.add_argument("root", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inventory":
            entries = inventory(args.root)
            text = to_csv(entries) if args.format == "csv" else json.dumps(entries, indent=2) + "\n"
            if args.output:
                args.output.write_text(text, encoding="utf-8")
            else:
                sys.stdout.write(text)
            return 0
        if args.command == "verify":
            entries = json.loads(args.manifest.read_text(encoding="utf-8"))
            result = verify(args.root, entries)
            print(json.dumps(result, indent=2))
            return 0 if not (result["missing"] or result["changed"]) else 1
        print(json.dumps(duplicates(inventory(args.root)), indent=2))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
