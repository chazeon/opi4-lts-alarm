# Known issues and untested parts

## Known issues

| Issue | Status |
| --- | --- |
| Overheats in a metal enclosure with poor contact | A thermal pad fixed it on our board ([details](heat-power.md)). |
| A72 cores compute wrong results | [Keep them off](#keep-the-two-big-cores-off). |
| Warm reboot can start the eMMC loader, which wrote to the SD card | [Power off instead](install-boot.md#do-not-warm-reboot). |
| SD card missed at power-on, or lost while running | Seen with both Armbian 6.1 and mainline. The card checked clean in a reader. Contact, slot or power are suspected. The eMMC system avoids it. |
| Wi-Fi times out if its module loads too early | Use the [supplied load-order configuration](wifi-bluetooth.md#load-order). |
| Reloading the wireless modules fails | Remove power. |
| pacman reports missing keys on a new system | `pacman-key --init`, then `pacman-key --populate archlinuxarm`. |

Harmless messages:

- `PCIe link training gen1 timeout!`: nothing is connected to PCIe.
- `hw perfevents: failed to probe PMU!` for `pmu_a72`: seen with `maxcpus=4`, which leaves the A72 cores off.

## Keep the two big cores off

On the one board tested, the Cortex-A72 cores returned wrong results with no kernel error: 1 of 79 rounds of a `gzip` check at 408 MHz and 20 of 106 at 816 MHz with all six cores loaded, and 23 of 186 at 816 MHz with only the A72 cores loaded. The four Cortex-A53 cores had no wrong result, including 606 rounds in a 15-minute run at up to 1.416 GHz. Keep `maxcpus=4` on the kernel command line. The cause is unknown, and it may be specific to this board or its power supply.

## Not tested

- CPU and GPU load together, and long checked runs.
- GPU under a desktop, and video playback on screen. A `glmark2` run completed, and H.264, HEVC, VP8 and VP9 hardware decode matched software output on 30-second 1080p clips.
- HDMI hotplug, and modes above 1080p. Test patterns displayed correctly at 1920x1080, 1280x720 and 1024x768.
- USB-C data and DisplayPort, USB transfer speed, PCIe.
- Headphone jack, microphone, 26-pin header, SPI, I2C and UART4.
- Suspend with real use: one `freeze` and one `mem` cycle woke correctly, but see [what was not checked](suspend.md).
- Long uptime. The longest recorded run is about 132 minutes, before the thermal pad.
- Any second board or board revision.
- A kernel update on the installed system.

## Reports help

If you try this, note the kernel package version, DTB, boot arguments, supply, cooling and what you saw. Remove MAC and IP addresses, network names and UUIDs from logs.
