"""Unit tests for Tools.AssetInspector.godot_pck using synthetic PCK v4 fixtures."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from Tools.AssetInspector.godot_pck import (
    FLAG_DIR_ENCRYPTED,
    FLAG_REL_FILEBASE,
    PCK_MAGIC,
    extract_entries,
    inspect_pck,
    read_entry_bytes,
    summarize_pck,
)


def _build_synthetic_pck_v4(
    dest: Path,
    files: list[tuple[str, bytes, int]],
    header_flags: int = FLAG_REL_FILEBASE,
) -> Path:
    file_base = 112
    payload = bytearray()
    dir_entries = []
    for path, content, eflags in files:
        rel_off = len(payload)
        payload.extend(content)
        dir_entries.append((path.encode("utf-8"), rel_off, len(content), hashlib.md5(content).digest(), eflags))

    dir_offset = file_base + len(payload)
    header = bytearray()
    header.extend(PCK_MAGIC)
    header.extend(struct.pack("<IIIII", 4, 4, 7, 2, header_flags))
    header.extend(struct.pack("<QQ", file_base, dir_offset))
    header.extend(b"\x00" * (file_base - len(header)))

    directory = bytearray()
    directory.extend(struct.pack("<I", len(dir_entries)))
    for raw_path, rel_off, size, md5_bytes, eflags in dir_entries:
        directory.extend(struct.pack("<I", len(raw_path)))
        directory.extend(raw_path)
        directory.extend(struct.pack("<QQ", rel_off, size))
        directory.extend(md5_bytes)
        directory.extend(struct.pack("<I", eflags))

    dest.write_bytes(bytes(header) + bytes(payload) + bytes(directory))
    return dest


def _build_synthetic_pck_v2(dest: Path, files: list[tuple[str, bytes, int]]) -> Path:
    file_base = 1024
    directory = bytearray()
    directory.extend(struct.pack("<I", len(files)))
    payload = bytearray()
    for path, content, eflags in files:
        raw_path = path.encode("utf-8")
        rel_off = len(payload)
        payload.extend(content)
        directory.extend(struct.pack("<I", len(raw_path)))
        directory.extend(raw_path)
        directory.extend(struct.pack("<QQ", rel_off, len(content)))
        directory.extend(hashlib.md5(content).digest())
        directory.extend(struct.pack("<I", eflags))

    header = bytearray()
    header.extend(PCK_MAGIC)
    header.extend(struct.pack("<IIIII", 2, 4, 2, 0, FLAG_REL_FILEBASE))
    header.extend(struct.pack("<Q", file_base))
    header.extend(b"\x00" * (96 - len(header)))
    body = bytes(header) + bytes(directory)
    pad = b"\x00" * (file_base - len(body))
    dest.write_bytes(body + pad + bytes(payload))
    return dest


def _build_synthetic_pck_v3(dest: Path, files: list[tuple[str, bytes, int]]) -> Path:
    file_base = 112
    payload = bytearray()
    dir_entries = []
    for path, content, eflags in files:
        rel_off = len(payload)
        payload.extend(content)
        dir_entries.append((path.encode("utf-8"), rel_off, len(content), hashlib.md5(content).digest(), eflags))

    dir_offset = file_base + len(payload)
    header = bytearray()
    header.extend(PCK_MAGIC)
    header.extend(struct.pack("<IIIII", 3, 4, 5, 0, FLAG_REL_FILEBASE))
    header.extend(struct.pack("<QQ", file_base, dir_offset))
    header.extend(b"\x00" * (file_base - len(header)))

    directory = bytearray()
    directory.extend(struct.pack("<I", len(dir_entries)))
    for raw_path, rel_off, size, md5_bytes, eflags in dir_entries:
        directory.extend(struct.pack("<I", len(raw_path)))
        directory.extend(raw_path)
        directory.extend(struct.pack("<QQ", rel_off, size))
        directory.extend(md5_bytes)
        directory.extend(struct.pack("<I", eflags))

    dest.write_bytes(bytes(header) + bytes(payload) + bytes(directory))
    return dest


class TestGodotPckInspector(unittest.TestCase):
    def test_inspect_v2_and_v3_and_invalid_magic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pck2 = _build_synthetic_pck_v2(Path(td) / "v2.pck", [("res://a.txt", b"v2data", 0)])
            h2, e2 = inspect_pck(pck2)
            self.assertEqual(h2.format_version, 2)
            self.assertEqual(len(e2), 1)
            data2, _ = read_entry_bytes(pck2, "a.txt")
            self.assertEqual(data2, b"v2data")

            pck3 = _build_synthetic_pck_v3(Path(td) / "v3.pck", [("b.txt", b"v3data", 0)])
            h3, e3 = inspect_pck(pck3)
            self.assertEqual(h3.format_version, 3)
            self.assertEqual(len(e3), 1)
            data3, _ = read_entry_bytes(pck3, "b.txt")
            self.assertEqual(data3, b"v3data")

            bad = Path(td) / "bad.pck"
            bad.write_bytes(b"NOPE" + b"\x00" * 120)
            with self.assertRaisesRegex(ValueError, "Invalid PCK magic"):
                inspect_pck(bad)

    def test_inspect_and_summarize_synthetic_pck_v4(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pck = _build_synthetic_pck_v4(
                Path(td) / "sample.pck",
                [
                    ("shaders/test.gdshader", b"shader_type spatial;\n", 0),
                    ("data/config.json", b'{"ok":true}', 0),
                ],
            )
            header, entries = inspect_pck(pck)
            self.assertEqual(header.format_version, 4)
            self.assertEqual((header.engine_major, header.engine_minor, header.engine_patch), (4, 7, 2))
            self.assertEqual(header.file_count, 2)
            self.assertEqual(len(entries), 2)

            summary = summarize_pck(pck)
            self.assertEqual(summary["encrypted_entries"], 0)
            self.assertEqual({e["ext"] for e in summary["extensions"]}, {".gdshader", ".json"})

    def test_read_and_selective_extract_with_sha256_and_budget(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            content = b"hello godot pck"
            pck = _build_synthetic_pck_v4(Path(td) / "sample.pck", [("data/hello.txt", content, 0)])

            data, sha = read_entry_bytes(pck, "data/hello.txt")
            self.assertEqual(data, content)
            self.assertEqual(sha, hashlib.sha256(content).hexdigest())

            out_dir = Path(td) / "extracted"
            receipts = extract_entries(pck, ["data/hello.txt"], out_dir, max_total_bytes=1024)
            self.assertEqual(len(receipts), 1)
            self.assertEqual(Path(receipts[0]["output_path"]).read_bytes(), content)
            self.assertEqual(receipts[0]["sha256"], sha)

            with self.assertRaisesRegex(ValueError, "exceeds budget"):
                extract_entries(pck, ["data/hello.txt"], out_dir, max_total_bytes=4)

    def test_rejects_encrypted_directory_and_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            enc_pck = _build_synthetic_pck_v4(
                Path(td) / "enc.pck", [("a.txt", b"x", 0)], header_flags=FLAG_DIR_ENCRYPTED
            )
            with self.assertRaisesRegex(ValueError, "encrypted"):
                inspect_pck(enc_pck)

            bad_pck = _build_synthetic_pck_v4(Path(td) / "bad.pck", [("../escape.txt", b"x", 0)])
            with self.assertRaisesRegex(ValueError, "Path traversal"):
                extract_entries(bad_pck, ["../escape.txt"], Path(td) / "out")


if __name__ == "__main__":
    unittest.main()
