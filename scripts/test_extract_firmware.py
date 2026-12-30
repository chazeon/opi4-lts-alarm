"""Offline tests for extract-firmware.py. No network access.

Synthetic files stand in for the firmware, with hashes patched into the module.
Set FIRMWARE_TEST_SOURCE to a directory holding the four real files to check the
stock hashes and the real PSKEY edit as well.
"""

import hashlib
import importlib.util
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "extract_firmware", HERE / "extract-firmware.py"
)
ef = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ef
SPEC.loader.exec_module(ef)

PSKEY_LINE = (
    b"# sample\r\n"
    b"feature_set = 0xBF, 0xFF, 0x8D, 0xFE, 0xDB, 0x3D, 0x7B, 0x87 # comment\r\n"
    b"other = 0xFF, 0xFF\r\n"
)
PSKEY_EDITED_LINE = PSKEY_LINE.replace(b"0xBF, 0xFF,", b"0xBF, 0xFE,")

CONTENT = {
    "bt_configure_pskey.ini": PSKEY_LINE,
    "bt_configure_rf.ini": b"rf-config\n",
    "uwe5622/wifi_2355b001_1ant.ini": b"wifi-config\n",
    "uwe5622/wcnmodem-38222.bin": b"\x00\x01fake-cp2" * 300 + b"\x00" * 50000,
}
DEST = {
    "bt_configure_pskey.ini": "bt_configure_pskey.ini",
    "bt_configure_rf.ini": "bt_configure_rf.ini",
    "uwe5622/wifi_2355b001_1ant.ini": "wifi_2355b001_1ant.ini",
    "uwe5622/wcnmodem-38222.bin": "uwe5622/wcnmodem-38222.bin",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def synthetic_items(content=CONTENT):
    return tuple(
        ef.Item(name, DEST[name], sha(data), "0" * 40) for name, data in content.items()
    )


def patched(test, items=None, edited=None):
    """Replace the pinned table and the edited PSKEY hash for one test."""
    quiet = mock.patch("sys.stdout", io.StringIO())
    quiet.start()
    test.addCleanup(quiet.stop)
    items = items if items is not None else synthetic_items()
    if edited is None:
        edited = sha(PSKEY_EDITED_LINE)
    for target, value in ((ef, "ITEMS"), (ef, "PSKEY_EDITED_SHA256")):
        patcher = mock.patch.object(
            target, value, items if value == "ITEMS" else edited
        )
        patcher.start()
        test.addCleanup(patcher.stop)


def write_tree(root: Path, content=CONTENT, prefix=""):
    for name, data in content.items():
        path = root / prefix / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


class EditPskeyTest(unittest.TestCase):
    def test_changes_only_byte_two(self):
        self.assertEqual(ef.edit_pskey(PSKEY_LINE), PSKEY_EDITED_LINE)

    def test_rejects_missing_assignment(self):
        with self.assertRaises(ef.FirmwareError):
            ef.edit_pskey(b"other = 0xFF, 0xFF\n")

    def test_rejects_two_assignments(self):
        with self.assertRaises(ef.FirmwareError):
            ef.edit_pskey(PSKEY_LINE + PSKEY_LINE)

    def test_rejects_byte_two_not_stock(self):
        with self.assertRaises(ef.FirmwareError):
            ef.edit_pskey(b"feature_set = 0xBF, 0xFE, 0x8D\n")

    @unittest.skipUnless(os.getenv("FIRMWARE_TEST_SOURCE"), "set FIRMWARE_TEST_SOURCE")
    def test_real_pskey_edit_hash(self):
        stock = (
            Path(os.environ["FIRMWARE_TEST_SOURCE"]) / "bt_configure_pskey.ini"
        ).read_bytes()
        self.assertEqual(
            sha(stock),
            "5a7a1f63fd68916201031d4b24a11dc67ae45f6cd695950bc325fb6a487ad0ac",
        )
        self.assertEqual(sha(ef.edit_pskey(stock)), ef.PSKEY_EDITED_SHA256)


class PinnedTableTest(unittest.TestCase):
    def test_pinned_hashes_and_urls(self):
        expected = {
            "bt_configure_pskey.ini": "5a7a1f63fd68916201031d4b24a11dc67ae45f6cd695950bc325fb6a487ad0ac",
            "bt_configure_rf.ini": "4044252baefdfa0e884b61d4c42f4d07f74a8f3121ba1923e782968d013d617d",
            "uwe5622/wifi_2355b001_1ant.ini": "1f3c40ec245a8d0b99ad1c23706597d6dd5008ab80cefb7bcc1956efc4e938f7",
            "uwe5622/wcnmodem-38222.bin": "8a49a087bc26a95f89f3df9d9f5780ab3463fbdfc6b71d3892e7bae8f2999260",
        }
        self.assertEqual({item.source: item.sha256 for item in ef.ITEMS}, expected)
        for item in ef.ITEMS:
            self.assertRegex(item.commit, r"^[0-9a-f]{40}$")
        self.assertEqual(ef.ITEMS[2].dest, "wifi_2355b001_1ant.ini")
        self.assertEqual(ef.ITEMS[3].dest, "uwe5622/wcnmodem-38222.bin")


class DirectorySourceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fw-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        patched(self)

    def test_reads_plain_tree(self):
        src = self.tmp / "src"
        write_tree(src)
        found = ef.read_directory(src)
        self.assertEqual(found, CONTENT)

    def test_reads_mounted_root_layout(self):
        root = self.tmp / "root"
        write_tree(root, prefix="usr/lib/firmware")
        self.assertEqual(ef.read_directory(root), CONTENT)

    def test_hash_mismatch_is_reported(self):
        src = self.tmp / "src"
        write_tree(src)
        (src / "bt_configure_rf.ini").write_bytes(b"changed\n")
        with self.assertRaisesRegex(ef.FirmwareError, "bt_configure_rf.ini"):
            ef.read_directory(src)

    def test_end_to_end_writes_tree_and_applies_fix(self):
        src = self.tmp / "src"
        write_tree(src)
        out = self.tmp / "out"
        self.assertEqual(ef.main(["--source", str(src), "--output", str(out)]), 0)
        self.assertEqual(
            (out / "bt_configure_pskey.ini").read_bytes(), PSKEY_EDITED_LINE
        )
        self.assertEqual(
            (out / "wifi_2355b001_1ant.ini").read_bytes(),
            CONTENT["uwe5622/wifi_2355b001_1ant.ini"],
        )
        self.assertEqual(
            (out / "uwe5622/wcnmodem-38222.bin").read_bytes(),
            CONTENT["uwe5622/wcnmodem-38222.bin"],
        )
        self.assertEqual(
            oct((out / "bt_configure_rf.ini").stat().st_mode & 0o777), "0o644"
        )

    def test_no_bt_fix_keeps_stock(self):
        src = self.tmp / "src"
        write_tree(src)
        out = self.tmp / "out"
        ef.main(["--source", str(src), "--output", str(out), "--no-bt-fix"])
        self.assertEqual((out / "bt_configure_pskey.ini").read_bytes(), PSKEY_LINE)

    def test_refuses_overwrite_and_writes_nothing(self):
        src = self.tmp / "src"
        write_tree(src)
        out = self.tmp / "out"
        (out / "bt_configure_rf.ini").parent.mkdir(parents=True)
        (out / "bt_configure_rf.ini").write_bytes(b"keep me\n")
        self.assertEqual(ef.main(["--source", str(src), "--output", str(out)]), 1)
        self.assertEqual((out / "bt_configure_rf.ini").read_bytes(), b"keep me\n")
        self.assertFalse((out / "bt_configure_pskey.ini").exists())
        self.assertFalse((out / "wifi_2355b001_1ant.ini").exists())

    def test_missing_file_writes_nothing(self):
        src = self.tmp / "src"
        write_tree(src)
        (src / "uwe5622/wcnmodem-38222.bin").unlink()
        out = self.tmp / "out"
        self.assertEqual(ef.main(["--source", str(src), "--output", str(out)]), 1)
        self.assertFalse(out.exists())


@unittest.skipUnless(
    shutil.which("mke2fs") and shutil.which("debugfs"), "needs e2fsprogs"
)
class ImageSourceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fw-img-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        patched(self)
        tree = self.tmp / "tree"
        write_tree(tree, prefix="lib/firmware")
        self.fs = self.tmp / "fs.ext4"
        subprocess.run(
            ["mke2fs", "-q", "-t", "ext4", "-d", str(tree), str(self.fs), "16M"],
            check=True,
            capture_output=True,
        )

    def mbr_disk(self, start_sector=2048):
        part = self.fs.read_bytes()
        mbr = bytearray(512)
        entry = bytes([0x80, 0, 0, 0, 0x83, 0, 0, 0]) + struct.pack(
            "<II", start_sector, len(part) // 512
        )
        mbr[446:462] = entry
        mbr[510:512] = b"\x55\xaa"
        disk = self.tmp / "disk.img"
        disk.write_bytes(bytes(mbr).ljust(start_sector * 512, b"\0") + part)
        return disk

    def test_raw_ext4(self):
        out = self.tmp / "out"
        self.assertEqual(ef.main(["--image", str(self.fs), "--output", str(out)]), 0)
        self.assertEqual(
            (out / "bt_configure_pskey.ini").read_bytes(), PSKEY_EDITED_LINE
        )
        self.assertEqual(
            (out / "uwe5622/wcnmodem-38222.bin").read_bytes(),
            CONTENT["uwe5622/wcnmodem-38222.bin"],
        )

    def test_mbr_disk_image(self):
        out = self.tmp / "out"
        self.assertEqual(
            ef.main(["--image", str(self.mbr_disk()), "--output", str(out)]), 0
        )
        self.assertEqual(
            (out / "wifi_2355b001_1ant.ini").read_bytes(),
            CONTENT["uwe5622/wifi_2355b001_1ant.ini"],
        )

    def test_non_ext4_file_is_rejected(self):
        junk = self.tmp / "junk.img"
        junk.write_bytes(b"\0" * 4096)
        self.assertEqual(
            ef.main(["--image", str(junk), "--output", str(self.tmp / "out")]), 1
        )


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fw-dl-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        patched(self)

    def test_download_urls_are_pinned(self):
        urls = []

        def fake_fetch(url):
            urls.append(url)
            return CONTENT[next(i.source for i in ef.ITEMS if url.endswith(i.source))]

        with mock.patch.object(ef, "fetch", side_effect=fake_fetch):
            files = ef.download_all()
        self.assertEqual(len(urls), 4)
        for url in urls:
            self.assertTrue(url.startswith(ef.RAW_BASE))
            self.assertRegex(
                url, r"raw.githubusercontent.com/armbian/firmware/[0-9a-f]{40}/"
            )
        self.assertEqual(files, CONTENT)

    def test_mismatched_download_writes_nothing(self):
        out = self.tmp / "out"
        with mock.patch.object(ef, "fetch", return_value=b"tampered"):
            self.assertEqual(ef.main(["--download", "--output", str(out)]), 1)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
