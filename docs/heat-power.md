# Heat and power

**Do not rely on a metal enclosure as the heatsink without checking that it touches the chips.** In ours, the board shut itself down from heat several times, some of them nearly idle. With the enclosure removed, idle temperature leveled off at about 59 °C in one run, where the enclosed board was still climbing past 70 °C. Load has not been tested without the enclosure.

## What to do

- Fit a heatsink with good contact, or give the board airflow, before loading it.
- Start with `maxcpus=4 cpufreq.default_governor=powersave`. The Arch kernel otherwise defaults to the `performance` governor.
- Never use `cpufreq.off=1`; it removes CPU throttling.
- Watch both sensors. The device tree shuts down at 90 °C.

  ```sh
  grep . /sys/class/thermal/thermal_zone*/{type,temp}
  ```

`rockchip_thermal` is a module, so there is no kernel temperature protection until it loads.

## Power supply

The board ran from a 5 V 3 A supply. SD card dropouts and failed SD starts were frequent, and weak input power is one suspect, not proven. One start with a 45 W USB-C PD charger stalled before U-Boot, but another cable was changed at the same time. If you see storage errors, try another supply, unplug USB and HDMI accessories, and reseat the card.
