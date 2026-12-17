# momentum

A small Linux command line tool for the **Sennheiser MOMENTUM M2 AEBT** (MOMENTUM Wireless, second generation).
It can do something the headphones have no button, app or setting for: **turn the noise cancelling off.**

```console
$ ./momentum anc off
ANC: off (via USB, verified on both chips)
```

> [!WARNING]
> **Use at your own risk. No warranty, no liability for anything.**
> This is an unofficial reverse engineering project. It writes to registers of the ANC chips through
> undocumented commands. The authors accept no liability for damaged headphones, lost data, hearing damage or
> any other harm, to the extent permitted by law. See [LICENSE](LICENSE).

This project is not affiliated with or endorsed by Sennheiser, Sonova, ams or Qualcomm. All product names and
trademarks belong to their owners.

## Features

| Command | Effect |
|---|---|
| `./momentum info` | name, firmware, Bluetooth address, battery, charging state, temperature (probably of the battery) |
| `./momentum prompts on\|off` | voice prompts on or off |
| `./momentum anc on` | full ANC, as shipped |
| `./momentum anc bass` | mutes only the microphone channel that cuts the bass; some ANC probably remains |
| `./momentum anc off` | mutes both ANC microphone channels |
| `./momentum anc status` | shows the current ANC state |
| `./momentum anc test-mute` | ANC off for 10 seconds, then restores it |

`./momentum --help` and `./momentum anc --help` list the remaining test commands. The tool uses the USB cable if it
is plugged in and Bluetooth otherwise. Force one with `--usb` or `--bt`.

### What to expect

- Without ANC the music has noticeably more bass and volume. That is one listener's impression without level
  matching. The feedback microphone inside the ear cup probably treats low notes as noise and cancels part of them.
- The setting is lost when the headphones restart: ANC is on again, because the firmware clears the bits during power-up.
- `on`, `bass` and `off` check the model, the firmware version and the chips before they write, and verify the
  result. On an error or Ctrl+C they write the previous values back. This can fail if the connection drops.

### Status

The 10-second tests of the same register values worked on one pair of headphones with firmware **1.0.14**.
The persistent `on`, `bass` and `off` commands have been tested on the headphones over USB and Bluetooth. After a
restart ANC is on again. After unplugging USB it stays off. Still open: behaviour during phone calls. ANC commands
refuse to run on any other model or firmware.

## Installation

You need Linux and Python 3.8 or newer. There are no Python dependencies. Bluetooth needs BlueZ (`bluetoothctl`).

For USB access without root, install the udev rule and plug the headphones in again:

```bash
sudo cp udev/70-momentum.rules /etc/udev/rules.d/
sudo udevadm control --reload
./momentum info
```

Over Bluetooth, pair and connect the headphones first.

> [!CAUTION]
> **Take the headphones off your head before you switch ANC.** There may be a brief hiccup while switching, such as a
> dropout, click or pop. Turn the volume down as well, and put the headphones back on once the command has finished.

Be careful with the volume afterwards: more bass tempts you to listen louder.

## How it works

The headphones speak "Nautilus", a Sennheiser protocol, over Bluetooth RFCOMM and USB HID. Two of its commands (17/01
and 17/02) read and write registers of two ANC chips, most likely ams AS3435. Setting the two microphone mute bits in
register 0x3D on both chips turns ANC off. The music path is not touched.

- [Nautilus protocol, DFU mode and firmware layout](nautilus/NOTES.md)
- [ANC registers and how the switch was found](disasm/ANC-Registers.md)
- [Nautilus commands in the firmware](disasm/COMMANDS.md)
- [Disassembly notes](disasm/README.md) and [comparison of two XAP modules for Ghidra](ghidra-mcp/comparison/README.md)

**No firmware is included**, nor any disassembly or decompiled code. The analysis scripts need your own dump. Do not
publish one: it is copyrighted and contains pairing data.

Some commands of the protocol can put the headphones into DFU mode, delete pairings or damage them permanently. Read
the warnings in the [notes](nautilus/NOTES.md) before sending anything that `momentum` does not offer.

## Tests

```bash
python3 -m unittest test_momentum
```

The tests use a simulated device and send nothing to the headphones. They need Python 3.10 or newer.

## Credits

Created with Fable 5.2 and some help from Astra 6.3.

- [Gadgetbridge](https://codeberg.org/Freeyourgadget/Gadgetbridge): its documentation of the Momentum 3 protocol was the starting point
- [Thaelz/ghidra-xap](https://github.com/Thaelz/ghidra-xap) and [SamL98/xap2](https://github.com/SamL98/xap2): XAP2 support for Ghidra

## License

[MIT](LICENSE), except for `disasm/XAP`. That directory contains a modified copy of Thaelz/ghidra-xap under
[LGPL-3.0](disasm/XAP/LICENSE), see its [notices](disasm/XAP/THIRD-PARTY-NOTICES.md).
