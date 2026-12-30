#!/usr/bin/env python3
"""Extract the four UWE5622 Wi-Fi/Bluetooth firmware files for Orange Pi 4 LTS.

Sources (choose one):
  --source DIR   a directory holding the files, e.g. a mounted root's /lib/firmware
  --image FILE   a raw ext4 image, or a disk image with an MBR and an ext4 partition
  --download     fetch from pinned armbian/firmware commits over HTTPS

Output: --output DIR receives the files in a tree relative to /usr/lib/firmware.
Every SHA-256 is checked before anything is written. Existing files are never
overwritten. The one-byte Bluetooth fix (feature_set byte 2, 0xFF -> 0xFE) is
applied unless --no-bt-fix is given.

Standard library only. Images need debugfs from e2fsprogs; no root is required.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

RAW_BASE = "https://raw.githubusercontent.com/armbian/firmware/"
MAX_DOWNLOAD = 8 * 1024 * 1024
SECTOR = 512
CHUNK = 4 * 1024 * 1024
EXT4_MAGIC = 0xEF53
PSKEY_NAME = "bt_configure_pskey.ini"
PSKEY_EDITED_SHA256 = "dea8104861a7ad104b3d6686e073f821cb0250b1b9d52fcc2ef7e69e8249b5dc"


class FirmwareError(Exception):
    """A user-facing failure. Nothing has been written when this is raised."""


@dataclass(frozen=True)
class Item:
    source: (
        str  # path inside the upstream firmware tree, also searched in dirs and images
    )
    dest: str  # path relative to /usr/lib/firmware
    sha256: str  # hash of the stock file
    commit: str  # armbian/firmware commit that holds this exact file


ITEMS = (
    Item(
        "bt_configure_pskey.ini",
        "bt_configure_pskey.ini",
        "5a7a1f63fd68916201031d4b24a11dc67ae45f6cd695950bc325fb6a487ad0ac",
        "9934dbd5541bb49e2063089437a981f752c87b7f",
    ),
    Item(
        "bt_configure_rf.ini",
        "bt_configure_rf.ini",
        "4044252baefdfa0e884b61d4c42f4d07f74a8f3121ba1923e782968d013d617d",
        "891a811955ff56e51b3f947f879b31b4bd25c6d7",
    ),
    Item(
        "uwe5622/wifi_2355b001_1ant.ini",
        "wifi_2355b001_1ant.ini",
        "1f3c40ec245a8d0b99ad1c23706597d6dd5008ab80cefb7bcc1956efc4e938f7",
        "aa3b57af2dbe3bc13b7dfba5ff8c152588a09d21",
    ),
    Item(
        "uwe5622/wcnmodem-38222.bin",
        "uwe5622/wcnmodem-38222.bin",
        "8a49a087bc26a95f89f3df9d9f5780ab3463fbdfc6b71d3892e7bae8f2999260",
        "aa3b57af2dbe3bc13b7dfba5ff8c152588a09d21",
    ),
)

# Prefixes tried inside a mounted root or an image, after the bare relative path.
ROOT_PREFIXES = ("", "lib/firmware/", "usr/lib/firmware/")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def edit_pskey(data: bytes) -> bytes:
    """Change byte 2 of the single feature_set assignment from 0xFF to 0xFE."""
    assignments = list(re.finditer(rb"(?m)^[ \t]*feature_set[ \t]*=", data))
    if len(assignments) != 1:
        raise FirmwareError(
            "expected exactly one feature_set assignment in the PSKEY file"
        )
    match = re.compile(
        rb"[ \t]*0x[0-9a-fA-F]{2}[ \t]*,[ \t]*(0xFF)(?=[ \t]*(?:,|[#;]|\r?$))",
        re.MULTILINE,
    ).match(data, assignments[0].end())
    if not match:
        raise FirmwareError(
            "the PSKEY feature_set does not have the stock 0xFF in byte 2"
        )
    return data[: match.start(1)] + b"0xFE" + data[match.end(1) :]


# --- sources -----------------------------------------------------------------


def read_directory(root: Path) -> dict[str, bytes]:
    """Return {item.source: bytes} for every item whose hash matches."""
    if not root.is_dir():
        raise FirmwareError(f"not a directory: {root}")
    found: dict[str, bytes] = {}
    for item in ITEMS:
        seen: list[str] = []
        for prefix in ROOT_PREFIXES:
            for rel in dict.fromkeys((item.source, item.dest)):
                path = root / (prefix + rel)
                if not path.is_file():
                    continue
                data = path.read_bytes()
                if sha256(data) == item.sha256:
                    found[item.source] = data
                    break
                seen.append(prefix + rel)
            if item.source in found:
                break
        if item.source not in found and seen:
            raise FirmwareError(f"hash mismatch for {item.source}: {', '.join(seen)}")
    return found


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "firmware-extract/1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise FirmwareError(f"download too large: {url}")
    return data


def download_all() -> dict[str, bytes]:
    found: dict[str, bytes] = {}
    for item in ITEMS:
        url = f"{RAW_BASE}{item.commit}/{item.source}"
        try:
            data = fetch(url)
        except OSError as error:
            raise FirmwareError(
                f"download failed for {item.source}: {error}"
            ) from error
        if sha256(data) != item.sha256:
            raise FirmwareError(
                f"downloaded {item.source} does not match its pinned SHA-256"
            )
        found[item.source] = data
    return found


def has_ext4_superblock(stream, offset: int) -> bool:
    stream.seek(offset + 1024 + 0x38)
    raw = stream.read(2)
    return len(raw) == 2 and struct.unpack("<H", raw)[0] == EXT4_MAGIC


def ext4_partitions(image: Path) -> list[tuple[int, int]]:
    """Return (byte offset, byte length) of each ext4 filesystem in the image."""
    with image.open("rb") as stream:
        if has_ext4_superblock(stream, 0):
            return [(0, image.stat().st_size)]
        stream.seek(0)
        mbr = stream.read(SECTOR)
        if len(mbr) != SECTOR or mbr[510:512] != b"\x55\xaa":
            raise FirmwareError(f"not an ext4 filesystem or an MBR disk image: {image}")
        result = []
        for index in range(4):
            entry = mbr[446 + 16 * index : 462 + 16 * index]
            kind = entry[4]
            start, count = struct.unpack("<II", entry[8:16])
            if kind != 0x83 or start == 0 or count == 0:
                continue
            offset = start * SECTOR
            if has_ext4_superblock(stream, offset):
                result.append((offset, count * SECTOR))
        if not result:
            raise FirmwareError(f"no Linux (0x83) ext4 partition found in {image}")
        return result


def sparse_copy(source, offset: int, length: int, target) -> None:
    """Copy a region, leaving all-zero chunks as holes to keep the copy small."""
    source.seek(offset)
    remaining = length
    while remaining > 0:
        chunk = source.read(min(CHUNK, remaining))
        if not chunk:
            break
        if chunk.strip(b"\0"):
            target.write(chunk)
        else:
            target.seek(len(chunk), os.SEEK_CUR)
        remaining -= len(chunk)
    target.truncate(length)
    target.flush()


def debugfs_cat(filesystem: Path, path: str) -> bytes | None:
    result = subprocess.run(
        ["debugfs", "-R", f"cat /{path}", str(filesystem)],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0 or not result.stdout:
        return None
    return result.stdout


def read_filesystem(filesystem: Path) -> dict[str, bytes]:
    found: dict[str, bytes] = {}
    for item in ITEMS:
        candidates = []
        for prefix in ("lib/firmware/", "usr/lib/firmware/", ""):
            for rel in dict.fromkeys((item.source, item.dest)):
                candidates.append(prefix + rel)
        for candidate in dict.fromkeys(candidates):
            data = debugfs_cat(filesystem, candidate)
            if data is not None and sha256(data) == item.sha256:
                found[item.source] = data
                break
    return found


def read_image(image: Path) -> dict[str, bytes]:
    if not image.is_file():
        raise FirmwareError(f"not a file: {image}")
    if shutil.which("debugfs") is None:
        raise FirmwareError("debugfs (e2fsprogs) is required for --image")
    best: dict[str, bytes] = {}
    with image.open("rb") as stream:
        partitions = ext4_partitions(image)
        for offset, length in partitions:
            if offset == 0 and length == image.stat().st_size and len(partitions) == 1:
                found = read_filesystem(image)
            else:
                with tempfile.TemporaryDirectory(prefix="firmware-extract-") as scratch:
                    copy = Path(scratch) / "partition.ext4"
                    with copy.open("w+b") as target:
                        sparse_copy(stream, offset, length, target)
                    found = read_filesystem(copy)
            if len(found) > len(best):
                best = found
            if len(best) == len(ITEMS):
                break
    return best


# --- assembly ----------------------------------------------------------------


def assemble(found: dict[str, bytes], bt_fix: bool) -> dict[str, bytes]:
    """Return {dest: bytes} after checking every source file was found."""
    missing = [item.source for item in ITEMS if item.source not in found]
    if missing:
        raise FirmwareError("not found with the expected hash: " + ", ".join(missing))
    files: dict[str, bytes] = {}
    for item in ITEMS:
        data = found[item.source]
        if item.source == PSKEY_NAME and bt_fix:
            data = edit_pskey(data)
            if sha256(data) != PSKEY_EDITED_SHA256:
                raise FirmwareError(
                    "edited PSKEY does not match the expected output hash"
                )
        files[item.dest] = data
    return files


def write_files(files: dict[str, bytes], output: Path) -> list[Path]:
    targets = {name: output / name for name in files}
    for target in targets.values():
        if os.path.lexists(target):
            raise FirmwareError(f"refusing to overwrite existing file: {target}")
    created: list[Path] = []
    try:
        for name, data in files.items():
            target = targets[name]
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            with target.open("xb") as stream:
                created.append(target)
                stream.write(data)
            target.chmod(0o644)
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return created


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="directory to receive the firmware tree",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--source",
        type=Path,
        help="directory holding the files, e.g. a mounted /lib/firmware",
    )
    group.add_argument("--image", type=Path, help="raw ext4 image or MBR disk image")
    group.add_argument(
        "--download",
        action="store_true",
        help="download from pinned armbian/firmware commits",
    )
    parser.add_argument(
        "--no-bt-fix", action="store_true", help="keep the stock PSKEY feature_set byte"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.source is not None:
            found = read_directory(args.source)
        elif args.image is not None:
            found = read_image(args.image)
        else:
            found = download_all()
        files = assemble(found, bt_fix=not args.no_bt_fix)
        created = write_files(files, args.output)
    except FirmwareError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for path in created:
        print(f"{sha256(path.read_bytes())}  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
