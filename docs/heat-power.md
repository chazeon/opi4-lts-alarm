# Heat and power

**The test board overheats in its enclosure.** The kernel shut it down (`HARDWARE PROTECTION shutdown (Temperature too high)`) four times:

| When | Conditions |
| --- | --- |
| About 150 s after boot | `cpufreq.off=1`, generating the pacman keyring |
| About 820 s | Installing packages, minutes after a load test, four cores at 408 MHz |
| About 1700 s | Nearly idle, four cores at 408 MHz |
| About 2200 s | No test running, four cores at 408 MHz |

The device tree shuts down at 90 °C. Poor contact between chip and heatsink, or trapped heat, is the main suspect but has not been confirmed. The board has no fan control in its device tree.

## What to do

- Check the thermal pad, heatsink contact and airflow before running it unattended.
- Keep `maxcpus=4 cpufreq.default_governor=powersave`. The Arch kernel otherwise defaults to the `performance` governor.
- Never use `cpufreq.off=1`; it removes CPU throttling.
- Without a display, try `video=HDMI-A-1:d` on the kernel command line.
- Watch both sensors:

  ```sh
  grep . /sys/class/thermal/thermal_zone*/{type,temp}
  ```

`rockchip_thermal` is a module, so there is no kernel temperature protection until it loads. Stop tests at about 80 °C. Our script that paused load at a limit did not prevent a shutdown.

## HDMI on and off

One idle run each, four cores at 408 MHz, CPU sensor. Room temperature was not recorded.

| Uptime | HDMI on | HDMI off |
| --- | --- | --- |
| 41 s | 44.4 °C | 46.9 °C |
| 342 s | 63.8 °C | 57.8 °C |
| 642 s | 71.1 °C | 61.3 °C |

Both were still rising, so this does not show that turning HDMI off is enough.

## Power supply

The board ran from a 5 V 3 A supply. SD card dropouts and failed SD starts were frequent, and weak input power is one suspect, not proven. One start with a 45 W USB-C PD charger stalled before U-Boot, but another cable was changed at the same time. If you see storage errors, try another supply, unplug USB and HDMI accessories, and reseat the card.
