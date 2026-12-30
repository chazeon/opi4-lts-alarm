# What a boot looks like

Excerpts from one cold boot of the test board from eMMC, with our U-Boot 2026.10 build and `linux-aarch64` 7.4-4. Lines are cut and shortened, and the root partition ID is removed. An Armbian loader prints different U-Boot lines.

## Serial console

```text
DDR Version 1.26 20210628
Channel 0: LPDDR4,416MHz
Bus Width=32 Col=10 Bank=8 Row=16 CS=1 Die Bus-Width=16 Size=2048MB
Channel 1: LPDDR4,416MHz
Bus Width=32 Col=10 Bank=8 Row=16 CS=1 Die Bus-Width=16 Size=2048MB
Boot1: 2019-03-14, version: 1.19
SdmmcInit=2 0
BootCapSize=100000
UserCapSize=14910MB
SdmmcInit=0 1
LoadTrust Addr:0x4000
Load uboot, ReadLba = 2000
NOTICE:  BL31: v1.3(release):845ee93
U-Boot 2026.10-opi4lts-install (Dec 29 2026 - 00:00:00 +0000)
Reset cause: POR
Model: OrangePi 4 LTS
DRAM:  4 GiB (total 3.9 GiB)
MMC:   mmc@fe320000: 1, mmc@fe330000: 0
Model: OrangePi 4 LTS
Hit any key to stop autoboot: 3 2 1 0
Scanning bootdev 'mmc@fe320000.bootdev':
Scanning bootdev 'mmc@fe330000.bootdev':
  0  extlinux     ready   mmc          1  mmc@fe330000.bootdev.part /boot/extlinux/extlinux.conf
** Booting bootflow 'mmc@fe330000.bootdev.part_1' with extlinux
Retrieving file: /boot/opi4/Image
append: console=ttyS2,1500000 console=tty1 root=PARTUUID=<removed> rootfstype=ext4 rootwait=30 rw loglevel=4 panic=0 maxcpus=4 cpufreq.default_governor=powersave fstab=no systemd.gpt_auto=0 systemd.ma
Retrieving file: /boot/opi4/board.dtb
Starting kernel ...
[    1.757769] rockchip-pcie f8000000.pcie: PCIe link training gen1 timeout!
[    2.633298] armv8-pmu pmu_a72: hw perfevents: failed to probe PMU!
Arch Linux ARM 7.4.0-4-aarch64-ARCH (ttyS2)
```

## Messages that looked harmless here

| Message | Meaning on this board |
| --- | --- |
| `SdmmcInit=0 1`, `Card did not respond to voltage select! : -110` | No SD card inserted |
| `rockchip-pcie ... PCIe link training gen1 timeout!` | Nothing is on the PCIe lanes |
| `armv8-pmu pmu_a72: hw perfevents: failed to probe PMU!` | Probably because `maxcpus=4` leaves the A72 cores off (not verified) |
| `sprdwl_get_fw_info length mismatch` | Wi-Fi still came up |

## HDMI console

Captured over HDMI after boot, with the Wi-Fi MAC address line blanked.

![HDMI console showing the Arch login prompt and Wi-Fi driver messages](images/hdmi-console.png)
