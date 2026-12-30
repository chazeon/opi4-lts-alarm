# Upstream status and contributing

Checked 29 December 2026. Nothing below has been submitted by us.

| Project | Status |
| --- | --- |
| Linux | No Orange Pi 4 LTS device tree in mainline or linux-next, and none found on the mailing lists |
| Arch Linux ARM | Ships the DTBs that Linux builds, so it would gain this board once Linux does |
| U-Boot | Only the generic Orange Pi RK3399 target |
| Armbian | Supports the board, including a U-Boot target and the UWE5622 driver |
| UWE5622 in Linux | Not in mainline. A [2020 draft](https://lkml.iu.edu/hypermail/linux/kernel/2010.2/00113.html) was withdrawn |

## Draft patches

**[`linux-dts`](../patches/linux-dts)**: board binding and DTS, against Linux `ec4bfec84a86`. They pass `dt_binding_check` and `dtbs_check`. The second patch says only build checks were done; since then the DTB booted once on the board. Wireless is [left out](kernel-dtb.md#with-only-an-upstream-dtb).

**[`uwe5622-mainline`](../patches/uwe5622-mainline)**: four patches for [sudtanj/uwe5622-mainline](https://github.com/sudtanj/uwe5622-mainline) at `69e2c41`: a receive length fix, firmware image selection, a build guard, and optional device tree parsing. Tested in QEMU and in one boot here.

Both are unsigned drafts prepared with AI assistance. A person must review them, settle authorship and add their own sign-off before submission. See the kernel's [device tree](https://docs.kernel.org/devicetree/bindings/submitting-patches.html) and [patch](https://docs.kernel.org/process/submitting-patches.html) rules.

## Earlier work to credit

- Paolo Sabatino: [Armbian support for the board](https://github.com/armbian/build/pull/3770).
- Igor Pecovnik: [U-Boot target and DT corrections](https://github.com/armbian/build/pull/11056).
- Furkan Kardame: [Manjaro DTS patch](https://github.com/wrmilling/manjaro-linux-pkgbuild-arm64/blob/master/1021-arm64-dts-rockchip-add-OrangePi-4-LTS.patch).
- The Armbian driver maintainers, and [LinuxMint-User/uwe5622-ng](https://github.com/LinuxMint-User/uwe5622-ng) for the Bluetooth setting.

## Useful next steps

1. Check the DTS against the schematic: supply parents, card detect, Ethernet delays.
2. Repeat cold boots, storage and thermal tests on other boards.
3. Submit the board DTS to Linux, then a U-Boot target.
4. Send driver fixes to [armbian/drivers](https://github.com/armbian/drivers).
