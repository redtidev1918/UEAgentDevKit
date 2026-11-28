"""Generic read-only Godot PCK (v2/v3/v4) indexer and selective extractor.

Strictly read-only on source .pck files. Enforces path-traversal guards,
extraction byte budgets, and records SHA-256 digests for every read or
extracted entry. Contains zero game-specific hardcoding.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import struct
import sys
from typing import Any


PCK_MAGIC = b"GDPC"
FLAG_DIR_ENCRYPTED = 1 << 0
FLAG_REL_FILEBASE = 1 << 1
ENTRY_FLAG_ENCRYPTED = 1 << 0


@dataclass(frozen=True)
class PckEntry:
    path: str
    offset: int
    size: int
    md5: str
    flags: int
    encrypted: bool


@dataclass(frozen=True)
class PckHeader:
    format_version: int
    engine_major: int
    engine_minor: int
    engine_patch: int
    flags: int
    dir_encrypted: bool
    file_base: int
    dir_offset: int
    file_size: int
    file_count: int


def _sanitize_rel_path(logical_path: str) -> PurePosixPath:
    """Reject absolute paths, drive prefixes, and '..' traversal segments."""
    clean = logical_path
    if clean.startswith("res://"):
        clean = clean[len("res://") :]
    clean = clean.replace("\\", "/").lstrip("/")
    if not clean or ":" in clean.split("/")[0]:
        raise ValueError(f"Unsafe or empty logical path: {logical_path!r}")
    rel = PurePosixPath(clean)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"Path traversal rejected: {logical_path!r}")
    return rel


def inspect_pck(pck_path: Path) -> tuple[PckHeader, list[PckEntry]]:
    """Read only the header and directory table of a Godot PCK v2/v3/v4 file."""
    pck_path = Path(pck_path).resolve(strict=True)
    file_size = pck_path.stat().st_size
    if file_size < 100:
        raise ValueError(f"File too small to be a valid Godot PCK: {file_size} bytes")

    with pck_path.open("rb") as stream:
        hdr = stream.read(128)
        if hdr[:4] != PCK_MAGIC:
            raise ValueError(f"Invalid PCK magic: {hdr[:4]!r} (expected {PCK_MAGIC!r})")

        fmt_ver, maj, min_, patch, flags = struct.unpack("<IIIII", hdr[4:24])
        dir_encrypted = bool(flags & FLAG_DIR_ENCRYPTED)
        if dir_encrypted:
            raise ValueError("PCK directory is encrypted; refusing to decrypt or bypass.")

        if fmt_ver == 2:
            file_base = struct.unpack("<Q", hdr[24:32])[0]
            dir_offset = 96
        elif fmt_ver >= 3:
            file_base, dir_offset = struct.unpack("<QQ", hdr[24:40])
            if dir_offset == 0 or dir_offset >= file_size:
                dir_offset = 104
        else:
            raise ValueError(f"Unsupported PCK format version: {fmt_ver}")

        stream.seek(dir_offset)
        raw_count = stream.read(4)
        if len(raw_count) < 4:
            raise ValueError("Unexpected EOF reading PCK file_count")
        file_count = struct.unpack("<I", raw_count)[0]

        entries: list[PckEntry] = []
        for idx in range(file_count):
            raw_slen = stream.read(4)
            if len(raw_slen) < 4:
                raise ValueError(f"Unexpected EOF at entry {idx}")
            slen = struct.unpack("<I", raw_slen)[0]
            if slen == 0 or slen > 4096:
                raise ValueError(f"Invalid path length {slen} at entry {idx}")
            raw_path = stream.read(slen)
            if len(raw_path) < slen:
                raise ValueError(f"Unexpected EOF reading path at entry {idx}")
            path = raw_path.rstrip(b"\x00").decode("utf-8", errors="replace")

            meta = stream.read(36)
            if len(meta) < 36:
                raise ValueError(f"Unexpected EOF reading metadata at entry {idx}")
            rel_off, size = struct.unpack("<QQ", meta[:16])
            md5_hex = meta[16:32].hex()
            eflags = struct.unpack("<I", meta[32:36])[0]
            abs_off = (file_base + rel_off) if (flags & FLAG_REL_FILEBASE or fmt_ver >= 2) else rel_off
            if abs_off + size > file_size:
                raise ValueError(f"Entry {path!r} exceeds PCK size ({abs_off}+{size} > {file_size})")

            entries.append(
                PckEntry(
                    path=path,
                    offset=abs_off,
                    size=size,
                    md5=md5_hex,
                    flags=eflags,
                    encrypted=bool(eflags & ENTRY_FLAG_ENCRYPTED),
                )
            )

    header = PckHeader(
        format_version=fmt_ver,
        engine_major=maj,
        engine_minor=min_,
        engine_patch=patch,
        flags=flags,
        dir_encrypted=dir_encrypted,
        file_base=file_base,
        dir_offset=dir_offset,
        file_size=file_size,
        file_count=len(entries),
    )
    return header, entries


def summarize_pck(pck_path: Path) -> dict[str, Any]:
    """Build a JSON-serializable audit summary without extracting any files."""
    header, entries = inspect_pck(pck_path)
    ext_counts: Counter[str] = Counter()
    ext_bytes: Counter[str] = Counter()
    dir_counts: Counter[str] = Counter()
    dir_bytes: Counter[str] = Counter()
    encrypted_count = 0

    for e in entries:
        if e.encrypted:
            encrypted_count += 1
        clean = e.path[6:] if e.path.startswith("res://") else e.path
        parts = clean.split("/")
        top = parts[0] if len(parts) > 1 else "<root>"
        ext = os.path.splitext(clean)[1].lower() or "<noext>"
        ext_counts[ext] += 1
        ext_bytes[ext] += e.size
        dir_counts[top] += 1
        dir_bytes[top] += e.size

    return {
        "pck": str(Path(pck_path).resolve()),
        "header": asdict(header),
        "encrypted_entries": encrypted_count,
        "extensions": [
            {"ext": ext, "count": cnt, "bytes": ext_bytes[ext]}
            for ext, cnt in ext_counts.most_common()
        ],
        "top_directories": [
            {"dir": d, "count": cnt, "bytes": dir_bytes[d]}
            for d, cnt in dir_counts.most_common()
        ],
    }


def read_entry_bytes(pck_path: Path, logical_path: str, max_bytes: int = 32 * 1024 * 1024) -> tuple[bytes, str]:
    """Read one unencrypted entry into memory with a size cap and return (bytes, sha256)."""
    _, entries = inspect_pck(pck_path)
    target = logical_path[6:] if logical_path.startswith("res://") else logical_path
    match = next((e for e in entries if e.path == logical_path or e.path == target or e.path == f"res://{target}"), None)
    if match is None:
        raise KeyError(f"Entry not found in PCK: {logical_path!r}")
    if match.encrypted:
        raise ValueError(f"Entry is encrypted: {logical_path!r}")
    if match.size > max_bytes:
        raise ValueError(f"Entry size {match.size} exceeds max_bytes budget {max_bytes}")

    with Path(pck_path).open("rb") as stream:
        stream.seek(match.offset)
        data = stream.read(match.size)
    return data, hashlib.sha256(data).hexdigest()


def extract_entries(
    pck_path: Path,
    logical_paths: list[str],
    output_dir: Path,
    max_total_bytes: int = 64 * 1024 * 1024,
) -> list[dict[str, Any]]:
    """Selectively extract specific entries under a strict byte budget and path guard."""
    _, entries = inspect_pck(pck_path)
    by_clean = {(e.path[6:] if e.path.startswith("res://") else e.path): e for e in entries}

    selected: list[tuple[PckEntry, PurePosixPath]] = []
    total_bytes = 0
    for req in logical_paths:
        rel = _sanitize_rel_path(req)
        key = rel.as_posix()
        entry = by_clean.get(key)
        if entry is None:
            raise KeyError(f"Entry not found in PCK: {req!r}")
        if entry.encrypted:
            raise ValueError(f"Refusing to extract encrypted entry: {req!r}")
        total_bytes += entry.size
        if total_bytes > max_total_bytes:
            raise ValueError(f"Total extraction size {total_bytes} exceeds budget {max_total_bytes}")
        selected.append((entry, rel))

    out_root = Path(output_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    receipts: list[dict[str, Any]] = []

    with Path(pck_path).open("rb") as stream:
        for entry, rel in selected:
            dest = (out_root / Path(*rel.parts)).resolve()
            if not dest.is_relative_to(out_root):
                raise ValueError(f"Resolved output escapes output_dir: {dest}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            stream.seek(entry.offset)
            data = stream.read(entry.size)
            dest.write_bytes(data)
            receipts.append(
                {
                    "logical_path": entry.path,
                    "output_path": str(dest),
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
    return receipts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_sum = sub.add_parser("summary", help="Print JSON summary of a Godot PCK")
    p_sum.add_argument("pck", type=Path)

    p_ls = sub.add_parser("list", help="List entry paths matching an optional prefix or suffix")
    p_ls.add_argument("pck", type=Path)
    p_ls.add_argument("--prefix", default="")
    p_ls.add_argument("--suffix", default="")

    p_ext = sub.add_parser("extract", help="Selectively extract entries under a byte budget")
    p_ext.add_argument("pck", type=Path)
    p_ext.add_argument("--out", type=Path, required=True)
    p_ext.add_argument("--max-mib", type=int, default=64)
    p_ext.add_argument("paths", nargs="+")

    args = parser.parse_args(argv)
    try:
        if args.command == "summary":
            print(json.dumps(summarize_pck(args.pck), ensure_ascii=False, indent=2))
            return 0
        if args.command == "list":
            _, entries = inspect_pck(args.pck)
            rows = [
                {"path": e.path, "size": e.size, "encrypted": e.encrypted}
                for e in entries
                if e.path.startswith(args.prefix) and e.path.endswith(args.suffix)
            ]
            print(json.dumps({"count": len(rows), "entries": rows}, ensure_ascii=False, indent=2))
            return 0
        if args.command == "extract":
            receipts = extract_entries(args.pck, args.paths, args.out, args.max_mib * 1024 * 1024)
            print(json.dumps({"extracted": receipts}, ensure_ascii=False, indent=2))
            return 0
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
