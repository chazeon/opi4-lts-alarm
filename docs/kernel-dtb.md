# Kernel and device tree

The kernel is the unmodified Arch Linux ARM `linux-aarch64` package, tested at 7.4-4 (`7.4.0-4-aarch64-ARCH`). It has no DTB for this board. Do not use `rk3399-orangepi.dtb`: that is a different board with other regulator, I/O voltage and Ethernet wiring.

## Two device trees

| | [Package DTS](../pkgbuild/orangepi4-lts-dtb/rk3399-orangepi-4-lts.dts) | [Upstream draft](../patches/linux-dts) |
| --- | --- | --- |
| Source | Armbian's 7.4 board file with local changes | Reduced rewrite for mainline review |
| Serial, SD, eMMC, Ethernet, USB host, HDMI video | Yes | Yes |
| HDMI audio, headphone codec, USB-C, PCIe | Described | Left out |
| Wi-Fi and Bluetooth | Yes | **No** |
| Tested | All results in this wiki unless noted | One boot: login, Ethernet at about 117 MB/s |

### With only an upstream DTB

If Linux, and so Arch Linux ARM, ships only the upstream draft, the board boots with wired network, USB and HDMI, but **Wi-Fi and Bluetooth stay off** even with the driver and firmware installed. The driver needs these extra nodes from the package DTS:

- `uwe-bsp` (`unisoc,uwe_bsp`): firmware path, GPIOs and SDIO settings.
- `sprd-wlan` (`sprd,uwe5622-wifi`): the Wi-Fi device.
- `sdio-pwrseq` and `&sdio0`: power sequence and the SDIO slot the chip sits on.

The first two belong to an out-of-tree driver, so they are not in the upstream draft. Keep using the package DTB if you need wireless.

## Changes from Armbian's file

Base: `rk3399-orangepi-4-lts.dts` from [armbian/build `f8c1147`](https://github.com/armbian/build/blob/f8c1147a24f7812bdda29ee6e0aa9386d9c904f3/patch/kernel/archive/rockchip64-7.4/dt/rk3399-orangepi-4-lts.dts).

| Change | Reason |
| --- | --- |
| Removed two `extcon` properties from `&u2phy0` | They need an Armbian-only driver. Without the change, the USB 2.0 host ports do not appear. |
| Disabled `&cdn_dp` (USB-C DisplayPort) | HDMI had no output while DisplayPort waited for its PHY. One trial each way. |
| Removed `sd-uhs-sdr104` from `&sdmmc` | SD read errors. This helped once, but errors later returned, so it is not a proven fix. |
| Added the missing `sdmmc_pwr` pin group, removed the `&i2s0` override | Needed to build against plain Linux 7.4 includes. |

## Build the DTB

The package contains only data, so any Arch machine with `base-devel` and `dtc` can build it:

```sh
cd pkgbuild/orangepi4-lts-dtb
makepkg -s
```

It downloads the matching v7.4 include files from the kernel's GitHub mirror and checks their SHA-256. The result is `/boot/dtbs/rockchip/rk3399-orangepi-4-lts.dtb`. `check()` compares it with the file that ran on the board and only warns on a difference.

**Build check:** on an x86-64 host and in an emulated Arch Linux ARM system, the recipe produced exactly the file that ran on the board (SHA-256 `faeeb174…`). `dtc` prints several warnings about unit addresses; they are expected.

## Kernel updates

The driver modules fit one exact kernel, so their package depends on that version, and `pacman -Syu` stops when a new kernel arrives. To update:

```sh
pacman -R uwe5622-linux-aarch64
pacman -Syu
# rebuild and install the driver package, then:
poweroff
```

Use Ethernet for this and keep a copy of the working `/boot/Image` with its `/usr/lib/modules` directory. We have not carried out a kernel update on the board yet.
