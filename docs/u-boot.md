# U-Boot on the Orange Pi 4 LTS

Both `2022.04-armbian` and `2026.10-opi4lts-install` cold-booted Arch from eMMC with the SD card removed. **You can keep the Armbian loader** for the [Arch install](install-boot.md).

## Boot chain

The RK3399 BootROM starts the vendor DDR code and Rockchip miniloader (Boot1). Boot1 loads trusted firmware and U-Boot. BL31 hands off to U-Boot, which reads `/boot/extlinux/extlinux.conf` and loads the Linux Image and DTB from that partition.

| eMMC user area, 512-byte sectors | Contents on the test board |
| --- | --- |
| 64–16383 | Vendor DDR 1.26 and Boot1 v1.19 |
| 16384–24575 | Four 1 MiB U-Boot copies starting at 16384, 18432, 20480 and 22528 |
| 24576–32767 | Two 2 MiB BL3X trust copies from the Armbian card, BL31 v1.3 `845ee93` |
| 32768 onward | Arch ext4 system partitions |

## Select a system slot

[Interrupt autoboot](serial.md#interrupt-autoboot). On the installed build, inspect the defaults, scan eMMC without booting and check partition 2.

```text
version
bdinfo
printenv bootdelay bootcmd boot_targets scriptaddr
bootflow scan -l mmc0
ext4ls mmc 0:2 /boot/extlinux
```

Each 7 GiB system has its own kernel, DTB and `extlinux.conf` selecting its root. **A** (eMMC partition 1) boots by default. For **B** (partition 2), run this once at `=>`.

```text
sysboot mmc 0:2 any ${scriptaddr} /boot/extlinux/extlinux.conf
```

Both reached Arch with the expected root. For A the equivalent command uses `0:1` (manual A untested). Check with `findmnt -no SOURCE /` in Linux. There is no automatic A/B failover.

## Reproduce the builds

The [script](../pkgbuild/uboot-orangepi4-lts/build.sh) checks SHA-256 for the mainline **U-Boot 2026.10** archive, local inputs and outputs. Both images matched the originals byte for byte on Arch x86-64 with AArch64 GCC 16.2.0 and binutils 2.47. Other toolchains are untested.

Install `base-devel curl aarch64-linux-gnu-gcc aarch64-linux-gnu-binutils dtc openssl python python-setuptools python-pyelftools swig`. Run from the wiki root as an ordinary user.

```sh
recipe="$PWD/pkgbuild/uboot-orangepi4-lts/build.sh"
work=$(mktemp -d) && cd "$work" || exit 1
curl -fLO https://sources.buildroot.net/uboot/u-boot-2026.10.tar.bz2
bash "$recipe" install
bash "$recipe" mmc
```

The [install defconfig](../pkgbuild/uboot-orangepi4-lts/orangepi-4-lts-install-rk3399_defconfig) adapts `orangepi-rk3399_defconfig` (EVB RK3399). The generic target assumes DDR3. We used the [LTS DTS](../pkgbuild/orangepi4-lts-dtb/rk3399-orangepi-4-lts.dts), U-Boot's includes and an [LPDDR4 supplement](../pkgbuild/uboot-orangepi4-lts/rk3399-orangepi-4-lts-u-boot.dtsi).

- **Hardware** — UART2 at 1500000, eMMC enabled, SD limited to 25 MHz without 1.8 V switching, SDIO disabled.
- **Boot** — After three seconds `bootflow scan -lb` tries extlinux only, SD then eMMC (`BOOT_TARGETS "mmc1 mmc0"` in `evb_rk3399.h`). The environment lives in RAM (`ENV_IS_NOWHERE`). No MMC or filesystem writes, `mmc` command, script boot, EFI, USB or networking.
- **Entry** — `CONFIG_TEXT_BASE=0x00200000`, initial stack `0x03f00000`. `install/obj/u-boot.bin` contains U-Boot proper plus its control DTB (527,096 bytes).
- **Packaging** — The [packer](../pkgbuild/uboot-orangepi4-lts/pack.py) adds a 2 KiB unsigned Rockchip `LOADER` header with load address **0x00200000**, Rockchip CRC and SHA-256, then zero-pads `install/uboot-slot.img` to 1 MiB. One copy, no SPL, TPL or trust firmware. A mainline `u-boot.itb` cannot replace it.

## RAM trial before writing

Before updating eMMC we chainloaded `2026.10-opi4lts-mmc` from `2022.04-armbian`. The trial build enables `mmc` and disables autoboot. Its [4 KiB ARM64 Image wrapper](../pkgbuild/uboot-orangepi4-lts/chain.S) enters U-Boot at **0x00800000**, reusing DDR setup and BL31. **Never flash this variant.**

We loaded `mmc/chain.Image` from eMMC. The old loader also needs a temporary [Linux 7.4 board DTB](kernel-dtb.md#build-the-dtb). This example assumes both files are under `/boot/opi4/` on eMMC partition 1. At the old prompt check `mmc list` and `bdinfo` first. Stop unless device 0 is eMMC, RAM starts at `0x00200000` and the load and stack ranges are free.

```text
ext4load mmc 0:1 007ff000 /boot/opi4/chain.Image 85e08
crc32 007ff000 85e08
ext4load mmc 0:1 01f00000 /boot/opi4/lts-7.4-nodp.dtb 10e13
crc32 01f00000 10e13
```

Require 548,360 and 69,139 bytes, CRCs `7bdc4eaf` and `c71a9f93` respectively. Only then use `booti 007ff000 - 01f00000`. This one-way handoff reached a second U-Boot prompt. The trial build listed both controllers, found extlinux on eMMC and booted Arch to login. SD was absent.

## eMMC update

**A wrong write can brick the board.** Verify the whole-device backup, partition map, stable power and [cooling](heat-power.md) first. Prove an independent recovery path. Stop if SD detection is unreliable. MaskROM recovery and automatic retry of other copies are untested.

The [initial install](install-boot.md#install-to-emmc) put Armbian U-Boot and trust in place. We later updated **only sectors 16384–18431** from running Arch and read them back. That is 2048 sectors at 8 MiB in the eMMC **user area**. Never target sector 0, sector 64, a filesystem partition or a hardware boot partition.

Flush writes and compare the full 1 MiB read-back before power-off. Substitute the verified whole eMMC device for `/dev/mmcblkX`. This check only reads the device.

```sh
sudo dd if=/dev/mmcblkX bs=512 skip=16384 count=2048 iflag=direct status=none | sha256sum
```

Expected SHA-256 for both the read-back and `uboot-slot.img`

```text
613636535d4ef61de976db077f7d8549eeee92af557de4dfd215d0fcaa425211
```

Check the MBR, vendor first stage, three remaining 2022.04 copies and trust against the backup. All stayed intact on our board. A hang after handoff has no known rollback.

## Known issues

- `recovery gpt fail!` preceded a successful cold boot on our MBR disk. Check for the expected U-Boot banner next.
- SD detection sometimes failed even on cold starts. SD reads and boot order with this build remain untested.
- One of the first three cold starts stopped at `=>` without deliberate input. Serial noise is only a hypothesis.
- [Never warm reboot](install-boot.md#do-not-warm-reboot) or use U-Boot `reset`. From Linux run `poweroff`, then remove power for at least 60 seconds.
