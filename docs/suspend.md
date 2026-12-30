# Suspend and resume

eMMC Arch 7.4, `maxcpus=4`, `powersave`, Wi-Fi driver loaded but not connected, Bluetooth attached, no SD card. One trial each of `rtcwake -m <mode> -s 30`.

`/sys/power/state` offers `freeze mem disk`; `mem_sleep` is `s2idle [deep]`.

| Mode | Result |
| --- | --- |
| `freeze` (s2idle) | Woke on the RTC alarm. Ethernet link, HDMI connector status, USB device count, `hci0`, SDIO and a Wi-Fi scan were the same or better afterwards. |
| `mem` (deep) | Same. No Oops or call trace. |

Both printed `xHC error in resume, USBSTS 0x411, Reinit` and recovered. Device resume took 1.3 s.

Not checked: the HDMI picture, real USB devices, Wi-Fi with an active connection, Bluetooth traffic, other wake sources, repeated cycles, and power drawn during sleep (the plug has no meter). Hibernate was not tried. The clock on the test board was not set (it read 2013).
