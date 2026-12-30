# Wi-Fi and Bluetooth

The UWE5622 is one SDIO chip with Wi-Fi and Bluetooth. It needs three things: the [package DTB](kernel-dtb.md), [vendor firmware](firmware.md) and an out-of-tree driver from [armbian/drivers](https://github.com/armbian/drivers/tree/main/uwe5622), pinned at `9b462ae`.

## Build and install

On the board, running the kernel version you will use:

```sh
pacman -S --needed base-devel linux-aarch64-headers bluez bluez-utils iw wpa_supplicant wireless-regdb
cd pkgbuild/uwe5622-linux-aarch64
makepkg                                  # as a normal user
pacman -U uwe5622-linux-aarch64-*.pkg.tar.*
systemctl enable bluetooth.service opi4-btattach.service opi4-wifi.service
poweroff
```

Install the firmware before the next start: `python3 scripts/extract-firmware.py --help`.

**Build check:** the recipe built and installed cleanly with `linux-aarch64-headers` 7.4-4 and GCC 16.1.1 in an Arch Linux ARM system under QEMU emulation. **Modules from this recipe have not been loaded on a board.** The results below used a cross-build of the same source with GCC 16.2.0.

The recipe passes these to the kernel build:

| Setting | Purpose |
| --- | --- |
| `CONFIG_RK_WIFI_DEVICE_UWE5622=y` | Rockchip variant; the driver's default DKMS file selects Allwinner |
| `CONFIG_WLAN_UWE5622=m` | Wi-Fi module `sprdwl_ng` |
| `CONFIG_TTY_OVERY_SDIO=m` | Bluetooth module `sprdbt_tty` |
| `CONFIG_TTY_OVERY_SDIO_BT_VENDOR_INIT=y`, also as a C define | The driver sets up Bluetooth itself, so no vendor `hciattach` is needed |

The stock kernel already has what the driver uses: `CFG80211`, `RFKILL`, `BT` and `BT_HCIUART` as modules with `BT_HCIUART_H4`, and `MMC_DW_ROCKCHIP` and `PWRSEQ_SIMPLE` built in.

## Load order

Bluetooth first, then Wi-Fi. Loading `sprdwl_ng` early through `modules-load.d` made its first command time out (`WIFI_CMD_SYNC_VERSION`), and reloading did not recover it. The two units do this:

1. `opi4-btattach.service` loads the modules and runs `btattach -B /dev/ttyBT0 -P h4`.
2. `opi4-wifi.service` waits for `hci0`, then loads `sprdwl_ng`.

**Update:** the order is a workaround, not a requirement. The failure comes from loading Wi-Fi before the SDIO slot is ready, apparently because the `reset_gpio` module loads late. In one boot, listing `reset_gpio` before `sprdwl_ng` in `/etc/modules-load.d/` brought Wi-Fi up at 8 seconds with no Bluetooth; it could scan, but connecting was not tried. The package still uses the two units.

If the chip gets stuck, remove power. Unloading and reloading the modules did not help.

## Bluetooth setting

With the stock `bt_configure_pskey.ini`, `hci0` fails with `Opcode 0x080f failed: -22`. Changing the second `feature_set` byte from `0xFF` to `0xFE` fixed it, if done before the first use after power-on. Armbian's firmware repository has [a similar fix](https://github.com/armbian/firmware/pull/154). The extraction script applies the change by default.

## Results

Tested on 7.4.0-4 with the cross-built modules:

- WPA2 at 5805 MHz, 80 MHz channel. In a 132-minute run, 7260 of 7260 pings and 14 of 14 downloads of 50 MB succeeded, averaging 20.8 MB/s. One run on one boot.
- Bluetooth powered on and a scan listed nearby devices, with Wi-Fi loaded in later boots.
- Occasional `status code:1` or `status code:37` lines appeared before a successful connection.

Untested: roaming, AP mode, WPA3, suspend with an active connection, pairing, audio, and heavy use of both radios together. Others report [5 GHz association failures](https://forum.armbian.com/topic/62017-no-wifi-and-bluetooth-on-fresh-install-debian-13-trixie-minimal-cli%09%09current-61844/) on this board, which we did not reproduce.

## The rewrite driver

[sudtanj/uwe5622-mainline](https://github.com/sudtanj/uwe5622-mainline) is a cleanup of the same driver aimed at Allwinner boards. With [our four patches](../patches/uwe5622-mainline) on commit `69e2c41` and `CONFIG_WCN_PARSE_DTS=y`, it connected on this board in one boot (WPA2 on 5 GHz, 30 of 30 pings). Bluetooth and longer runs were not tested, so the package uses the Armbian driver.
