# UWE5622 firmware for Orange Pi 4 LTS

The Wi-Fi and Bluetooth stack of the Orange Pi 4 LTS (UWE5622 chip) needs four firmware files that are not in the Arch Linux ARM packages. This project does not redistribute them. [`scripts/extract-firmware.py`](../scripts/extract-firmware.py) obtains them on your own machine from a source you choose.

## Files

| Installed as (under `/usr/lib/firmware/`) | SHA-256 of the stock file | Size |
| --- | --- | --- |
| `bt_configure_pskey.ini` | `5a7a1f63fd68916201031d4b24a11dc67ae45f6cd695950bc325fb6a487ad0ac` | 5284 |
| `bt_configure_rf.ini` | `4044252baefdfa0e884b61d4c42f4d07f74a8f3121ba1923e782968d013d617d` | 3050 |
| `wifi_2355b001_1ant.ini` | `1f3c40ec245a8d0b99ad1c23706597d6dd5008ab80cefb7bcc1956efc4e938f7` | 6703 |
| `uwe5622/wcnmodem-38222.bin` | `8a49a087bc26a95f89f3df9d9f5780ab3463fbdfc6b71d3892e7bae8f2999260` | 1753088 |

The script changes one byte in `bt_configure_pskey.ini`: byte 2 of the `feature_set` list goes from `0xFF` to `0xFE`. This clears the LMP Park bit, which stops the Bluetooth controller from rejecting its default link policy. The edited file has SHA-256 `dea8104861a7ad104b3d6686e073f821cb0250b1b9d52fcc2ef7e69e8249b5dc`. Pass `--no-bt-fix` to keep the stock byte.

## Where the files come from

The `--download` option fetches from [armbian/firmware](https://github.com/armbian/firmware), each file at a pinned commit, and checks the stock hash before use:

| File | Commit |
| --- | --- |
| `bt_configure_pskey.ini` | [`9934dbd5`](https://github.com/armbian/firmware/tree/9934dbd5541bb49e2063089437a981f752c87b7f) |
| `bt_configure_rf.ini` | [`891a8119`](https://github.com/armbian/firmware/tree/891a811955ff56e51b3f947f879b31b4bd25c6d7) |
| `uwe5622/wifi_2355b001_1ant.ini` and `uwe5622/wcnmodem-38222.bin` | [`aa3b57af`](https://github.com/armbian/firmware/tree/aa3b57af2dbe3bc13b7dfba5ff8c152588a09d21) |

The `bt_configure_pskey.ini` commit is the parent of [`1f85287`](https://github.com/armbian/firmware/commit/1f85287ae73534659c74f6256114ad3b5ac902f7), which changed the byte to 0xFE. Upstream's current file therefore already has the fix, and `--download` applies the same edit itself. The stock hashes above were checked by downloading from these commits.

The armbian/firmware repository declares no licence in its GitHub metadata. The redistribution terms of these files are unverified, so this project does not copy them.

## Running the script

Standard library only; tested with Python 3.14. Use `--image` only with e2fsprogs installed (`debugfs`). No root is needed.

```sh
# 1. From a mounted official or Armbian root (a /lib/firmware directory)
python3 scripts/extract-firmware.py --source /mnt/root/lib/firmware --output ./uwe5622-fw

# 2. From a raw ext4 image or a whole SD/eMMC disk image with an MBR
python3 scripts/extract-firmware.py --image ./armbian-root.img --output ./uwe5622-fw

# 3. From the pinned upstream commits (needs network)
python3 scripts/extract-firmware.py --download --output ./uwe5622-fw
```

The script reads every file and checks its SHA-256 before writing anything. It refuses to overwrite an existing file in the output directory. The output directory mirrors `/usr/lib/firmware/`. Each written file's hash is printed.

Tests, offline:

```sh
python3 -m unittest discover -s scripts -p 'test_extract_firmware.py'
```

Set `FIRMWARE_TEST_SOURCE` to a directory of the four stock files to also check their hashes and the real edit.

## Installing

Run as root on the Arch Linux ARM system. Copy without overwriting:

```sh
sudo cp -rn ./uwe5622-fw/. /usr/lib/firmware/
```

`cp -n` does not overwrite existing files, but it skips them silently, so first check that none of the four paths already exists. This script provides only the firmware. The kernel modules that load it (`sprdwl_ng`, `sprdbt_tty`, `uwe5622_bsp_sdio`) come from the [`uwe5622-linux-aarch64` package](../pkgbuild/uwe5622-linux-aarch64/PKGBUILD).
