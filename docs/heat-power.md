# Heat and power

**Do not rely on a metal enclosure as the heatsink without checking that it touches the chips.** In ours, the board shut itself down from heat several times, some of them nearly idle. With the enclosure removed, idle temperature leveled off at about 59 °C in one run, where the enclosed board was still climbing past 70 °C.

After we fitted a thermal pad, idle temperature was 46 to 48 °C and a 20-minute computation on the four A53 cores at 408 MHz reached 60 °C. With `schedutil`, 15 minutes at up to 1.416 GHz on the four cores leveled off at about 84 °C, with brief clock reductions by the kernel. Combined CPU and GPU load is untested.

## What to do

- Fit a heatsink with good contact, or give the board airflow, before loading it.
- Start with `maxcpus=4 cpufreq.default_governor=powersave`. The Arch kernel otherwise defaults to the `performance` governor.
- Never use `cpufreq.off=1`; it removes CPU throttling.
- Watch both sensors. The device tree slows the CPU from 82 °C and shuts down at 90 °C.

  ```sh
  grep . /sys/class/thermal/thermal_zone*/{type,temp}
  ```

`rockchip_thermal` is a module, so there is no kernel temperature protection until it loads.

## Power supply

The board ran from a 5 V 3 A supply. SD card dropouts and failed SD starts were frequent, and weak input power is one suspect, not proven. **The board did not work from a 45 W USB-C PD charger**: it did not respond to it. Use a plain 5 V supply. If you see storage errors, try another supply, unplug USB and HDMI accessories, and reseat the card.
