# Hardware reference

Component reference for the Orange Pi 4 LTS. Status describes the mainline 7.4 tests recorded so far, unless noted.

- **Tested**: a test record shows the function working.
- **Tested (partial)**: some checks passed, others are untested.
- **Untested**: no record of a test.
- **Not working**: a record shows a failure.

| Component | Chip | Linux driver | Status | Notes |
| --- | --- | --- | --- | --- |
| SoC | Rockchip RK3399 | n/a | Tested | Boots mainline 7.4 from RAM and from eMMC. |
| CPU cores | 2x Cortex-A72 + 4x Cortex-A53 | arm64, cpufreq-dt | Tested (partial) | Runs on the four A53 cores at 408 MHz (`maxcpus=4`, `powersave`). The A72 cores returned [wrong results](known-issues.md#keep-the-two-big-cores-off); higher clocks are not qualified. |
| GPU | Arm Mali-T860 MP4 | panfrost | Tested (partial) | `glmark2` reports `Mali-T860 (Panfrost)`, score about 170. Desktop use untested. |
| Video decoder | Rockchip VPU (`rkvdec`, `rk3399-vpu-dec`) | rockchip_vdec, hantro_vpu | Tested | H.264, HEVC, VP8 and VP9 output matched software on 1080p clips. Encoder untested. |
| 2D engine | Rockchip RGA | rockchip-rga | Untested | Device node enumerates. |
| RAM | 4 GiB LPDDR4 | n/a | Tested | Kernel reports about 3.8 GiB usable. |
| eMMC | 16 GB, maker not recorded (HS400, 8-bit) | sdhci-of-arasan | Tested | Arch Linux ARM boots from eMMC with no SD card. |
| microSD | SD slot | dw_mmc-rockchip | Tested (unreliable) | Reads work, but the test board had I/O errors and missed cards at boot. Cause not established. |
| Wi-Fi | Unisoc UWE5622 (combo chip, SDIO) | out-of-tree `sprdwl_ng` and `uwe5622_bsp_sdio` | Tested (partial) | 5 GHz WPA2 connection, 30/30 pings. 132-minute soak with 0 lost pings. AP mode, roaming, throughput untested. |
| Bluetooth | Same UWE5622 combo chip (SDIO) | out-of-tree `sprdbt_tty` | Tested (partial) | Controller comes up only with an edited PSKEY config. A 30 s scan found 9 devices. Pairing, data, audio untested. |
| Ethernet MAC | Synopsys DesignWare GMAC (`gmac` node) | stmmac, dwmac-rk | Tested (partial) | 1000 Mb/s link and DHCP lease. Ping works. Throughput untested. |
| Ethernet PHY | Motorcomm YT8531C (RGMII) | PHY driver (not recorded) | Tested (partial) | Same test as the MAC. |
| USB 3.0 | DesignWare DWC3 (`usbdrd3_0`, `usbdrd3_1`) | xHCI (dwc3) | Untested (controller only) | Registered on mainline. No device transfers recorded on mainline. |
| USB 2.0 | EHCI and OHCI (`usb_host0`, `usb_host1`) | ehci, ohci | Tested (controller only) | Six root hubs registered on mainline. No devices tested. |
| HDMI | Rockchip HDMI TX (`hdmi` node) | rockchip-drm (DRM) | Tested (partial) | `modetest` patterns shown at 1920x1080, 1280x720 and 1024x768. Hotplug and modes above 1080p untested. DisplayPort (`cdn_dp`) disabled in the DTB. |
| HDMI audio | I2S2 to HDMI | simple-audio-card (`hdmi-sound`) | Tested | A 1 kHz tone was captured over HDMI. |
| Audio codec | Everest ES8316 (I2C1) | snd-soc-es8316 | Untested | Codec node present in the DTB. Headphone and microphone not tested. |
| PMIC | Rockchip RK808 (I2C0) | rk808 MFD, regulators, RTC | Tested (partial) | Boots, RTC registers. Per-rail checks not done. |
| CPU regulators | Silergy SYR827 and SYR828 | fan53555 | Tested (partial) | Boots with these regulator entries. |
| PCIe | Rockchip PCIe controller (`pcie0`) | rockchip-pcie | Untested | Probe fails with `-110` (link training timeout) with nothing attached. No card tested. |
| Debug UART | UART2, console `ttyS2` at 1500000 baud | 8250 serial, earlycon | Tested | Used for all boot logs. 3.3 V TTL. Pinout is in the manual (section 2.13). |
| Power input | 5 V DC | n/a | Tested (5 V 3 A) | Use a plain 5 V supply. The board did not respond to a USB-C PD charger. |
| USB-C PD controller | FUSB302 (I2C4) | fusb302 | Not working | Deferred and fails to register on mainline 7.4. |
| Thermal sensors | RK3399 TSADC (`cpu-thermal`, `gpu-thermal`) | rockchip_thermal | Tested | Readings seen. Shutdown from temperature on the mainline tests (see notes). |
| GPIO and buses | 26-pin header, GPIO controllers 0 to 4 | gpio-rockchip, i2c, spi | Untested | Controllers enumerate. I2C3 is enabled. I2C8, SPI1 and UART4 are disabled in the DTB, and SPI1 and UART4 share pins. |
| Mini-PCIe | Mini-PCIe slot (manual section 3.20) | rockchip-pcie | Untested | Depends on the PCIe row. |
| Camera | MIPI camera connector (manual section 3.32) | not in DTB | Untested | Not tested. |
| Display | MIPI display connector (manual section 3.33) | not in DTB | Untested | Not tested. |
| Touch controller | FT5x06 (I2C4 node in DTB) | edt-ft5x06 | Untested | Node present, no panel tested. |

## Notes

- **Sources.** Chip names mostly come from device-tree compatible strings in the board DTB, and were not checked against the parts on the board. The CPU and GPU models are RK3399 specifications. The manual text could not be read in full, so port counts, connector types and HDMI version are not listed.
- **Heat.** See [heat and power](heat-power.md). Never boot with `cpufreq.off=1`.
- **Wi-Fi and Bluetooth.** Both need the out-of-tree driver and vendor firmware. See [the setup page](wifi-bluetooth.md).
