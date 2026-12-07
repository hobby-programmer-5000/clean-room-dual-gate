"""Zero-dependency SHA-256 contract lock & tamper verifier for Clean-Room Dual-Gate (Usage & API Mode).

Locks Phase 1 design artifacts (`MASTER_BLUEPRINT.md`, `MODULE_CONTRACTS.json`, golden tests)
before Phase 2 workers start, and verifies byte-exact integrity before Phase 3 Clean-Room L1 audit.

Usage:
  python scripts/contract_lock.py lock MASTER_BLUEPRINT.md MODULE_CONTRACTS.json --manifest .contract_lock.json
  python scripts/contract_lock.py lock MASTER_BLUEPRINT.md --readonly
  python scripts/contract_lock.py verify --manifest .contract_lock.json
  python scripts/contract_lock.py unlock --manifest .contract_lock.json
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import pathlib
import stat
import sys
from typing import Any


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _set_readonly(path: pathlib.Path, readonly: bool) -> None:
    mode = path.stat().st_mode
    if readonly:
        os.chmod(path, mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    else:
        os.chmod(path, mode | stat.S_IWUSR)


def lock_files(
    files: list[pathlib.Path],
    manifest_path: pathlib.Path,
    readonly: bool = False,
    base_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    root = (base_dir or manifest_path.parent).resolve()
    entries: dict[str, dict[str, Any]] = {}
    for fp in files:
        resolved = fp.resolve()
        if not resolved.exists() or not resolved.is_file():
            raise FileNotFoundError(f"Cannot lock missing file: {fp}")
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            rel = resolved.as_posix()
        digest = sha256_file(resolved)
        size = resolved.stat().st_size
        if readonly:
            _set_readonly(resolved, True)
        entries[rel] = {
            "sha256": digest,
            "size_bytes": size,
            "readonly": readonly,
        }

    manifest = {
        "schema": "clean-room-dual-gate-contract-lock/v1",
        "locked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "base_dir": root.as_posix(),
        "files": entries,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_manifest(manifest_path: pathlib.Path) -> tuple[bool, list[str]]:
    if not manifest_path.exists():
        return False, [f"Manifest not found: {manifest_path}"]
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent.resolve()
    mismatches: list[str] = []
    files = data.get("files", {})
    if not files:
        return False, ["Manifest contains 0 locked files."]

    for rel, meta in files.items():
        candidate = pathlib.Path(rel)
        target = candidate if candidate.is_absolute() else (root / candidate)
        if not target.exists():
            mismatches.append(f"MISSING: {rel}")
            continue
        actual_sha = sha256_file(target)
        expected_sha = meta.get("sha256", "")
        if actual_sha != expected_sha:
            mismatches.append(
                f"TAMPERED: {rel} (expected {expected_sha[:12]}..., got {actual_sha[:12]}...)"
            )
    return len(mismatches) == 0, mismatches


def unlock_manifest(manifest_path: pathlib.Path) -> list[str]:
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent.resolve()
    unlocked: list[str] = []
    for rel in data.get("files", {}):
        candidate = pathlib.Path(rel)
        target = candidate if candidate.is_absolute() else (root / candidate)
        if target.exists():
            _set_readonly(target, False)
            unlocked.append(rel)
    return unlocked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="SHA-256 contract lock and tamper verifier for Clean-Room Dual-Gate."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lock = sub.add_parser("lock", help="Hash and lock Phase 1 contract files.")
    p_lock.add_argument("files", nargs="+", type=pathlib.Path, help="Files to lock.")
    p_lock.add_argument(
        "--manifest",
        type=pathlib.Path,
        default=pathlib.Path(".contract_lock.json"),
        help="Path to write lock manifest JSON.",
    )
    p_lock.add_argument(
        "--readonly",
        action="store_true",
        help="Also strip write permissions on locked files.",
    )

    p_ver = sub.add_parser("verify", help="Verify locked files match SHA-256 manifest.")
    p_ver.add_argument(
        "--manifest",
        type=pathlib.Path,
        default=pathlib.Path(".contract_lock.json"),
        help="Path to lock manifest JSON.",
    )

    p_un = sub.add_parser("unlock", help="Restore write permissions on locked files for L3 revision.")
    p_un.add_argument(
        "--manifest",
        type=pathlib.Path,
        default=pathlib.Path(".contract_lock.json"),
        help="Path to lock manifest JSON.",
    )

    args = parser.parse_args(argv)
    if args.cmd == "lock":
        manifest = lock_files(args.files, args.manifest, readonly=args.readonly)
        print(f"CONTRACT_LOCK_OK: {len(manifest['files'])} file(s) locked -> {args.manifest}")
        for rel, meta in manifest["files"].items():
            print(f"  {rel}: {meta['sha256'][:16]}... ({meta['size_bytes']} B, readonly={meta['readonly']})")
        return 0

    if args.cmd == "verify":
        ok, mismatches = verify_manifest(args.manifest)
        if ok:
            print(f"CONTRACT_VERIFY_PASS: all locked files intact ({args.manifest})")
            return 0
        print("CONTRACT_VERIFY_FAIL:", file=sys.stderr)
        for m in mismatches:
            print(f"  - {m}", file=sys.stderr)
        return 1

    if args.cmd == "unlock":
        unlocked = unlock_manifest(args.manifest)
        print(f"CONTRACT_UNLOCK_OK: restored write permission on {len(unlocked)} file(s)")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
