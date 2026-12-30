# Install and boot chain

## How the board boots

| Stage | Where (512-byte sectors) | On the test board |
| --- | --- | --- |
| DDR setup and Rockchip miniloader | 64 to 16383 | Vendor files, never replaced |
| U-Boot | 16384 to 24575 | Armbian 2022.04, later our 2026.10 build |
| Trusted firmware (BL31) | 24576 to 32767 | From the same Armbian card |
| Root partition, ext4 | from 32768 | Arch Linux ARM |

U-Boot reads `/boot/extlinux/extlinux.conf` from the root partition and loads the kernel and DTB from there. No initramfs is needed: the MMC and ext4 drivers are built into the Arch kernel.

If the SD card is missed at power-on, the loader on eMMC runs instead. On a new board that is the vendor's Android U-Boot.

## Install to an SD card

**This exact sequence has not been run.** Each part was tested in another arrangement: the Armbian loader with this partition start and `extlinux.conf` on eMMC, and Arch from its own SD partition with the kernel started by hand. Connect a [serial console](#serial-console) for the first boot.

1. Write an Armbian image for the Orange Pi 4 LTS to the card. We use only its loader, from the first 16 MiB. We tested the one reporting `U-Boot 2022.04-armbian`. Newer images carry a different U-Boot.
2. Check with `sfdisk -l` that the root partition starts at sector 32768 or later. Do not touch anything below it. Then, as root, with `/dev/sdX1` replaced by that partition:

   ```sh
   mkfs.ext4 /dev/sdX1
   mount /dev/sdX1 /mnt
   bsdtar -xpf ArchLinuxARM-aarch64-latest.tar.gz -C /mnt
   ```

3. Build the [DTB package](kernel-dtb.md#build-the-dtb) (any Arch machine will do) and unpack it:

   ```sh
   bsdtar -xf orangepi4-lts-dtb-*.pkg.tar.* -C /mnt boot
   ```

4. Create `/mnt/boot/extlinux/extlinux.conf`. Get the PARTUUID with `blkid -s PARTUUID -o value /dev/sdX1`.

   ```text
   DEFAULT arch
   LABEL arch
       LINUX /boot/Image
       FDT /boot/dtbs/rockchip/rk3399-orangepi-4-lts.dtb
       APPEND root=PARTUUID=<partuuid> rootfstype=ext4 rootwait rw console=ttyS2,1500000 console=tty1 panic=0 maxcpus=4 cpufreq.default_governor=powersave
   ```

   Keep `maxcpus=4` and `powersave` until you have checked your [cooling](heat-power.md). Never add `cpufreq.off=1`.
5. Make `reboot` halt instead, for the reason [below](#do-not-warm-reboot). Create `/mnt/etc/systemd/system/systemd-reboot.service.d/10-no-warm-reboot.conf`:

   ```ini
   [Unit]
   SuccessAction=
   SuccessAction=halt
   ```

6. Unmount, boot, and connect Ethernet. The tarball has well-known default passwords and may start SSH, so use a trusted network and change both passwords first. Then:

   ```sh
   pacman-key --init
   pacman-key --populate archlinuxarm
   pacman -Syu
   pacman -U --overwrite '/boot/dtbs/*' orangepi4-lts-dtb-*.pkg.tar.*
   ```

   The tarball may hold an older kernel than 7.4, which we have not booted with this DTB.
7. Run `poweroff`, cut power, and start again. Then add [firmware](firmware.md) and [Wi-Fi](wifi-bluetooth.md).

## Install to eMMC

Our system runs from eMMC with no card inserted. We wrote it from a system running in RAM, with the eMMC unmounted: the root partition from sector 32768, then the Armbian card's sectors 16384 to 32767 to the same place, then a new MBR. Sectors 64 to 16383 kept the vendor first stage. Every range was read back and compared.

This erases Android. A wrong offset or a power cut can leave the board unable to start, and we have not tested recovery through MaskROM mode. Back up the whole eMMC and prove that a card boots first.

The eMMC now holds two 7 GiB system partitions. The second is started by hand from the U-Boot prompt; there is no automatic fallback:

```text
sysboot mmc 0:2 any ${scriptaddr} /boot/extlinux/extlinux.conf
```

## U-Boot versions

- **2022.04-armbian** boots Arch from `extlinux.conf`. This is the simplest choice.
- **2026.10**, our own build, replaced the first of four U-Boot copies on eMMC and cold-boots Arch. It is not packaged here. One of its first three cold boots stopped at the prompt, as if a key had been pressed. Whether the miniloader falls back to a later copy is untested. This vendor miniloader needs U-Boot linked at `0x00200000` and wrapped in Rockchip's `LOADER` format; a mainline `u-boot.itb` is not a drop-in replacement.

## Do not warm reboot

After `reboot -f` from mainline, the board started the vendor loader on eMMC instead of the SD card, and that loader wrote two 4 KiB blocks to the card's unused gap. The suspected cause is the card staying at 1.8 V. We have not retested since replacing the eMMC loader. Use `poweroff`, then remove power. `reboot -f` bypasses the halt setting above.

## Serial console

1500000 baud, 8N1, no flow control, 3.3 V TTL. Cross TX and RX, connect GND, and leave VCC unconnected. In Linux it is `ttyS2`.
