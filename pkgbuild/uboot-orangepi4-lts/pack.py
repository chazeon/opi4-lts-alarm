# SPDX-License-Identifier: GPL-2.0-or-later
"""Wrap the tested U-Boot proper and control DTB in one unsigned Rockchip slot."""
from hashlib import sha256
from pathlib import Path
from struct import pack

payload = Path("obj/u-boot.bin").read_bytes()
if sha256(payload).hexdigest() != "72583902e3187b1cda6634f436571eaec79631ef4d41b08eb7222489b61741c3":
    raise SystemExit("Payload differs from the tested build. Refusing to package it.")

# The pinned payload is already four-byte aligned. Rockchip CRC is MSB first.
crc = 0
for byte in payload:
    crc ^= byte << 24
    for _ in range(8):
        crc = ((crc << 1) ^ (0x04C10DB7 if crc >> 31 else 0)) & 0xFFFFFFFF

address = 0x00200000
digest = sha256(payload + pack("<III", address, len(payload), 32)).digest()
header = pack("<8s6I32s", b"LOADER  ", 0, 0, address, len(payload), crc, 32, digest)
slot = (header.ljust(2048, b"\0") + payload).ljust(1 << 20, b"\0")
if sha256(slot).hexdigest() != "613636535d4ef61de976db077f7d8549eeee92af557de4dfd215d0fcaa425211":
    raise SystemExit("LOADER slot differs from the tested build.")
with open("uboot-slot.img", "xb") as output:
    output.write(slot)
