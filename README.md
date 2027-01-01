# Arch Linux ARM on the Orange Pi 4 LTS

![fastfetch on the board's HDMI console: Arch Linux ARM, Orange Pi 4 LTS, kernel 7.4.0](docs/images/hero.png)

Notes, patches and package recipes for running Arch Linux ARM with its stock mainline kernel on the Orange Pi 4 LTS (RK3399, UWE5622 Wi-Fi/Bluetooth).

**Read this first.** Everything here comes from one board, and most results are single trials in December 2026. That board overheated in its metal enclosure until a thermal pad was fitted, and its two A72 cores compute wrong results ([keep them off](docs/known-issues.md#keep-the-two-big-cores-off)). Read [heat and power](docs/heat-power.md) before leaving yours unattended, and keep a working SD card or other recovery path.

| Works (tested) | Limits |
| --- | --- |
| Boot from eMMC and SD with `linux-aarch64` 7.4-4 | Leave by power-off, not warm reboot |
| Ethernet at 1000 Mb/s | |
| Wi-Fi, WPA2 on 5 GHz, 132-minute soak without loss | Out-of-tree driver and vendor firmware |
| Bluetooth controller and scan | Pairing and audio untested |
| HDMI 1080p console and HDMI audio; 720p and 1024x768 test patterns | |
| GPU (`Mali-T860`, Panfrost); hardware H.264, HEVC, VP8 and VP9 decode | Decode checked with GStreamer on 30 s 1080p clips |
| Suspend (`s2idle` and `deep`), RTC wake | One cycle each; HDMI picture and active connections unchecked |
| Four A53 cores at 408 MHz | A72 cores gave wrong results; higher clocks not qualified |

## Pages

**Before you start**

1. [Heat and power](docs/heat-power.md)
2. [Serial console](docs/serial.md) and [what a boot looks like](docs/boot-log.md)

**Set up**

3. [Install Arch Linux ARM](docs/install-boot.md)
4. [Firmware](docs/firmware.md)
5. [Wi-Fi and Bluetooth](docs/wifi-bluetooth.md)
6. [Graphics and video](docs/graphics-video.md)
7. [Suspend and resume](docs/suspend.md)

**How it works**

8. [Hardware and chips](docs/hardware.md)
9. [Kernel and device tree](docs/kernel-dtb.md)
10. [U-Boot, boot chain and slot selection](docs/u-boot.md) (optional; the Armbian loader works)

**Status**

11. [Known issues and untested parts](docs/known-issues.md)
12. [Upstream status and contributing](docs/contributing.md)

## Files

- [`pkgbuild/uboot-orangepi4-lts`](pkgbuild/uboot-orangepi4-lts/build.sh) builds the RAM trial and the single U-Boot copy used on eMMC.
- [`pkgbuild/orangepi4-lts-dtb`](pkgbuild/orangepi4-lts-dtb/PKGBUILD): the device tree, including the Wi-Fi and Bluetooth nodes.
- [`pkgbuild/uwe5622-linux-aarch64`](pkgbuild/uwe5622-linux-aarch64/PKGBUILD): the UWE5622 kernel modules and two systemd units.
- [`scripts/extract-firmware.py`](scripts/extract-firmware.py): collects the vendor firmware, which is not included here.
- [`patches/linux-dts`](patches/linux-dts): draft device tree series for mainline Linux.
- [`patches/uwe5622-mainline`](patches/uwe5622-mainline): draft fixes for a separate driver rewrite. The packages do not use them.

## Licences

- The video screenshot shows *Big Buck Bunny*, © Blender Foundation, under CC BY 3.0.
- The board DTS is `GPL-2.0+ or MIT`. Its header names the copyright holders (Rockchip, Akash Gajjar, Armbian). The kernel files it includes are downloaded at build time and keep their own licences.
- The U-Boot supplement, RAM wrapper and packer are GPL-2.0-or-later. U-Boot and its configuration follow U-Boot's licensing terms.
- The UWE5622 driver is GPL-2.0 and is downloaded from Armbian. Patches follow the licence of the files they change.
- The Wi-Fi and Bluetooth firmware belongs to its vendor. We have not confirmed any permission to redistribute it, claim no rights to it, and do not ship it.
- Unless marked otherwise, the text, recipes and scripts written for this repository are under the [MIT licence](LICENSE). The DTS, patches, driver and firmware are not covered by it.
