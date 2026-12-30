# Known issues and untested parts

## Known issues

| Issue | Status |
| --- | --- |
| Overheats in a metal enclosure with poor contact | [Details](heat-power.md). Load without it is untested. |
| Warm reboot can start the eMMC loader, which wrote to the SD card | [Power off instead](install-boot.md#do-not-warm-reboot). |
| SD card missed at power-on, or lost while running | Seen with both Armbian 6.1 and mainline. The card checked clean in a reader. Contact, slot or power are suspected. The eMMC system avoids it. |
| Wi-Fi times out if its module loads too early | Use the [supplied units](wifi-bluetooth.md#load-order). |
| Reloading the wireless modules fails | Remove power. |
| pacman reports missing keys on a new system | `pacman-key --init`, then `pacman-key --populate archlinuxarm`. |

Harmless messages:

- `PCIe link training gen1 timeout!`: nothing is connected to PCIe.
- `hw perfevents: failed to probe PMU!` for `pmu_a72`: seen with `maxcpus=4`, which leaves the A72 cores off.

## Not tested

- Six cores or high clocks under sustained load. Default clocks ran only in short early boots, one of which hit SD read errors.
- GPU and video decode beyond one short run: a `glmark2` benchmark completed (score 170) and VP8 and VP9 hardware decode matched software output. H.264 and HEVC output is unchecked, and on-screen playback is untested.
- HDMI hotplug, and modes above 1080p. Test patterns displayed correctly at 1920x1080, 1280x720 and 1024x768.
- USB-C data and DisplayPort, USB transfer speed, PCIe.
- Headphone jack, microphone, 26-pin header, SPI, I2C and UART4.
- Suspend and resume.
- Long uptime. The longest recorded run is about 132 minutes, and later runs in the enclosure ended in heat shutdowns.
- Any second board or board revision.
- A kernel update on the installed system.

## Reports help

If you try this, note the kernel package version, DTB, boot arguments, supply, cooling and what you saw. Remove MAC and IP addresses, network names and UUIDs from logs.
