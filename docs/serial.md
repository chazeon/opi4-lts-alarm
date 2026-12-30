# Serial console

We used a CH340 USB adapter and picocom at **1500000 baud, 8N1, no flow control**. The board console is UART2 (`ttyS2` in Linux).

## Connect with power off

Check that the adapter signals are **3.3 V TTL**. The debug port is a separate **3-pin header** beside the large GPIO header, not the UART pins on that header. Starting from the board's corner, the pins are **GND, RXD, TXD**, as pictured in §2.13.1 (page 49) of the [Orange Pi 4 LTS user manual](https://manuals.plus/m/81eb46d2df6b40a773f6b61fed3714184dae6ebd7e9a5664b5307da6121d38da_optim.pdf#page=55). This is a third-party copy of Orange Pi's manual.

![Wiring between a CH340 adapter and the board's debug header](images/serial-wiring.svg)

The drawing shows the adapter and wire colours we used: an HW-597 module with orange for ground, red from the adapter's RXD and brown from its TXD. Your wires may differ, so go by the pin labels.

| USB adapter | Board |
| --- | --- |
| GND | GND |
| RX | TXD |
| TX | RXD |
| VCC | **Leave disconnected** |

## Interrupt autoboot

On the Linux host, identify the adapter and substitute its device for `/dev/ttyUSB0`. Open one terminal before powering the board.

```sh
ls -l /dev/serial/by-id/
picocom -b 1500000 -d 8 -y n -p 1 -f n /dev/ttyUSB0
```

Press **Ctrl-A, Ctrl-V** to check settings. Power on and tap **Space** during the three-second countdown. For `2022.04-armbian` the delay can be zero, so start tapping at the first DDR output. Stop at `=>`, clear stray spaces with **Ctrl-U**, then type `version`. Check the echo before Enter. See [U-Boot commands and slot selection](u-boot.md#select-a-system-slot).

## Healthy cold boot

With no keys pressed, look for these milestones on eMMC (abbreviated).

```text
DDR Version 1.26
U-Boot 2026.10-opi4lts-install
Model: OrangePi 4 LTS
Hit any key to stop autoboot:  3
/boot/extlinux/extlinux.conf
Starting kernel ...
Linux version 7.4.0-4-aarch64-ARCH
```

## Troubleshooting

- **Old USB adapter** — Not every adapter manages 1500000 baud. The manual recommends a CH340 and reports the CP2102 failing on Windows 10 and Ubuntu 18.04 and 20.04. We used a CH340.
- **Silent or garbled** — Check the device again after USB reconnects, common ground and crossed signals. Close any second reader.
- **Output but no input** — Check adapter TX to board RX. If `Starting kernel` appeared, the interrupt window has passed. [Power off fully](install-boot.md#do-not-warm-reboot) before trying again.
- **Linux goes quiet** — Check `console=ttyS2,1500000` in the selected extlinux entry.
- **Unexpected `2014.10-RK3399-06` or rockusb** — Stop and power down. The board may have missed SD and started the vendor eMMC loader, which has written to SD before.
