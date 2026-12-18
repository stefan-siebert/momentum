# MOMENTUM M2 AEBT: Nautilus protocol

As of 2026-12-18

## WARNING
- **`01/06` = `Service_EnterDfu`: NEVER SEND IT CASUALLY**, only deliberately to read out the firmware
  (see below). The headphones are out of action until they are restarted. It was sent by accident twice on
  2026-12-15 (by a scan and by `nautilus_check.py`), and both times the headphones started blinking.
  The earlier suspicion against 01/08, 01/09 and 01/0E was wrong.
- **Never write firmware** (DFU_DNLOAD), not even your own backup: this is untested, and the
  `.dfu` files from the Sennheiser Updater are for other devices.
- Do not scan blindly. Dangerous even without data: 02/17 and 06/13 (clear pairings),
  02/03 and 13/03 (reboot), 02/25 and 0C/05 (DSP reset).
- Writing to flash, PSKeys, memory or calibration (11/02, 03/19, 0D/03-04, 0C/02, 03/00/02, 10/06, 02/20,
  and 03/13 and 10/08, which store filter values permanently)
  can damage the device permanently. Only exception so far: 0C/02 for DSP memory through `dsp_eq_write.py`, which limits
  the addresses to the unused equalizer bank 7, the two bank pointers and the on/off flag of the equalizer.
- USB HID: both times a GAIA frame with checksum (flags=1) was sent, a USB reset occurred.

## DFU mode
There are two stages. Both show up as 1395:ffff (tested over USB on 2026-12-17):
1. **Intermediate stage** after 01/06: a Bluetooth adapter (btusb, created as hciX, the timeout does not matter)
   plus DFU interface 2 (fe/01/01). GETSTATUS = `appIDLE`. Reading out does not work here yet.
2. **Real DFU mode** after `DFU_DETACH` + USB reset: only DFU interface 0 (fe/01/02) is left,
   GETSTATUS = `dfuIDLE`.
- Attributes 0x07: download, upload, manifestation tolerant; transfer size 1023; DFU version 1.01
- **Way out of both stages: unplug the USB cable, plug it in again, switch on.** After that the device came
  back as 1395:004b each time, with Nautilus and Bluetooth working.
- After 01/06 without a cable (2026-12-15): odd blinking, buttons do not respond, Bluetooth disconnected.
  When plugged in, the device restarts and shows up as 1395:004c, not as a DFU device. So for
  DFU mode the cable must already be plugged in when the command is sent.

## Transport
- Bluetooth Classic, RFCOMM, service "Nautilus", UUID 1ddce62a-ecb1-4455-8153-0743c87aec9f
- The channel has always been 2 so far; better look it up via SDP (`sdp_dump.py <MAC>`)
- No GAIA service and no SPP (0x1101) in SDP
- **Services in the firmware (2026-12-18, read from the service records in `vm.app`, not from the device):** 1200 (device
  ID), 110A/110B (audio), 110C/110E/110F (remote control), 1108/1131/111E/1203 (headset and hands-free), Nautilus, and
  180F (battery) with ATT. Nautilus is the only 128-bit UUID.
- **No Apple accessory protocol:** the iAP UUID (00000000-deca-fade-deca-deafdecacaff) and the strings "iAP" and "Apple"
  occur neither in `vm.app` nor in the two full firmware files.
- **Low Energy only for the battery:** advertising data at byte 0x490F8 of `vm.app` (flags 0x0A, service 180F), and a
  GATT table from about 0x49160 with device name (2A00), appearance (2A01) and battery level (2A19). There is no vendor
  service, so Nautilus cannot be reached over Low Energy. An iOS app could therefore only read the battery level.
  Not checked: whether the firmware switches the advertising on, and the stack firmware inside the chip.

## Frame (fields are u16 little endian)
    EB FE | 0001 | type | 0000 | length | CRC | group | command | data | 2A
- Length and CRC-8 (poly 0x07, init 0xFF) cover group + command + data
- Escaping: 2A -> 3F 2F, 3F -> 3F 3F
- An additional 2A before the first frame of a connection
- Type 0x0001: request/response; 0x1001: rejection (interpretation)
- 0x1001 with group only: unknown group; with group + command: unknown command (interpretation)

## USB HID (tested: ping 01/01 is answered, `usb_ping.py`)
    01 | EB FE | 0001 | 0004 | 0000 | length | CRC | group | command | data, padded with 00 to 107 bytes
- Report ID 01, device 1395:004c (switched off) or 1395:004b (switched on), read and write via hidraw (reply after about 10 ms)
- Differences from Bluetooth: type 0x0004 instead of 0x0001, no 2A, no escaping
- The fourth field is the device address, 0 = main device
- 004b is also a USB sound card and sends media keys as report 2. Nautilus works the same way there:
  `../momentum info` succeeded on 2026-12-17 (01/02-05, 12/01, 12/02).
- The udev rule must cover both IDs: [70-momentum.rules](../udev/70-momentum.rules), idProduct 004[bc]
- 01/06 (EnterDfu) starts DFU mode here too, see above.

## Firmware backup (successful on 2026-12-17)
- Two identical reads of 1615344 bytes each. The dump is not included in this repository.
- Format `CSR-dfu2`, length in the header (u32 LE at offset 0x0A) = file size, ends with the `iFel` block.
  The 16-byte DFU suffix ("UFD") is missing.
- Open: whether this is the whole flash and whether it could be written back. Not a proven recovery image.
- **Do not share your dump: it contains settings with a pairing** (address of the paired adapter and
  very likely the link key), see "Image layout".
- The last 128 bytes of the stack are zero in the dump, while the MB Pro 1 file has data there. This is
  probably an RSA-1024 signature that is missing from the readout. Writing it back would then likely be rejected.
- Script: `dfu_read_firmware.py <output prefix> <USB port>`. **Starts without asking**: 01/06, DFU_DETACH,
  USB reset, two reads. It writes no firmware to the headphones. `lsusb -t` helps to find the port.
- Access needs an additional udev rule for the DFU device. Remove it afterwards:
  `SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="1395", TAG+="uaccess"`

## Image layout (2026-12-17)
All offsets refer to the dump of version 1.0.14. Words are u16 LE, 32-bit values have the high word first
(except in the header).

| Offset | Content |
|---|---|
| 0x0 | Header `CSR-dfu2`, file size at 0x0A, stack size (u32 LE) at 0x78 |
| 0x4C8 | Build name as UTF-16LE (missing here in the updater files) |
| 0x5D6 | Loader + stack, starts with `CSRbcfw1`, 0xB4AC0 bytes |
| 0xB5096 | Settings (PSKeys): `[1][count]`, then `[2][key][length in words][data]` each; 51 entries |
| 0xB5484 | File system `iFel` (= "File" with swapped bytes), up to 0x18A5D4 |

- Stack build: `gdn_16unified_fl_bt4.0_26h_1304260705_ble_encr128 2013-04-26` (gdn = probably Gordon)
- Loader: part of the firmware and, like the stack, made by CSR. The header names the same build for `LOADER=`
  and `STACK=`, at 0x10 (ASCII, shortened) and 0x4C8 (UTF-16LE, complete). The stack block also
  contains `CSR - bc7` at 0xAE164 (probably BlueCore 7, fits the CSR8670).
  - Interpretation: in the intermediate DFU stage the normal firmware is still running. The loader provides the real DFU mode.
  - Open: whether a DFU update overwrites the loader and whether the chip has emergency boot code in ROM.
    With a damaged loader, USB will probably no longer help. That would leave only SPI (open the device,
    test points and adapter needed, access possibly locked; untested).
- File system: magic, size in words (u32), number of entries (u16), then 12 bytes each:
  name offset with flags in the top bits (0x80 = directory), data offset or first child entry,
  length in bytes or number of children. Offsets are in words from the magic, entries count from 1.
- Unpack: `fw_unpack.py <image.bin> <new directory>`; the other scripts expect the result in
  `../firmware/extracted`. Also works with the `.dfu` files from the updater.
- Content: `vm.app` (main program, XAP code, 300562 bytes), `img1/img1.kap` and `img2/img2.kap`
  (DSP programs, 83832 bytes each), 20 prompts/tones `sbc/*.sbc` (numbers 1-17, 23-25; SBC, 16 kHz, mono).
- `vm.app` contains "Sennheiser Presence", "Nautilus", "AT+CSRBATT" and "+XAPL", among others.
- PSKey 0x2638 (CONNLIB42, 13 words): pairing. The values are deliberately not listed here.

### Prompts (listened to on 2026-12-17, paraphrased)
| No. | Prompt |
|---|---|
| 1 | Power on |
| 2 | Power off |
| 3 | Connected |
| 4 | Lost connection |
| 5 | Call rejected |
| 6 | Voice dialing |
| 7 | Speed dialing |
| 8 | Call ended |
| 9 | Volume max |
| 10 | Volume min |
| 11 | Recharge headset |
| 12 | Estimated 3 hours playtime |
| 13 | Between 3 and 5 hours playtime |
| 14 | Between 5 and 11 hours playtime |
| 15 | Between 11 and 18 hours playtime |
| 16 | Between 18 and 22 hours playtime |
| 17 | Ringtone (same as SP 10/SP 20) |
| 18-22 | not present |
| 23 | Pairing |
| 24 | No device found |
| 25 | Disconnected |

- Battery levels 1-6 (12/01) correspond to prompts 11-16. Level 6 = "18 to 22 hours"
  is confirmed (2026-12-17, 4.07 V, no charger), level 5 = "11 to 18 hours" is
  confirmed (2026-12-17), levels 1-4 are inferred. `momentum info` shows the playtime
  based on this. To check: note the level when the headphones announce the playtime.

## Relation to other Sennheiser devices (files from Updater 2.1.2701)
| Device | Version | Stack build |
|---|---|---|
| BTD 500 | 1.0.11 | elv_8unified bt3.0 25b, 2011-01-14 |
| BTD 800 | 1.1.15 | gdn_16unified bt4.0 26f, 2012-05-04 |
| **M2 AEBT** | 1.0.14 | gdn_16unified bt4.0 26h, 2013-04-26 |
| MB Pro 1 | 1.1.3 | gdn_16unified bt4.0 26h, 2013-04-26 |
| SP 10 / SP 20 | 1.2.24 | gdn_16unified bt4.2 28a, 2015-05-26 |

- The stacks of the M2 and the MB Pro 1 are byte-identical except for 4 bytes in the header and the last 128 bytes.
- `sbc/17.sbc` is identical to `Ringtone.sbc` of the SP 10/SP 20. `vm.app` and the DSP programs
  differ on every device (except SP 10 = SP 20).
- The version numbers do not follow the age of the stack. Each series probably has its own count.
- Despite the common base: do not flash firmware from other devices.

## Firmware on the web (2026-12-17: nothing found)
- Sennheiser Updater 2.1.2701 downloads from download.senncom.com. The 46 models in
  `HeadSetupVersionInfo.xml` are office devices. The M2 is not among them.
- The server answers with 410 and the domain is parked: do not download anything from there.
- Internet Archive: no firmware from this server. Searching sennheiser.com failed (503/504), still open.

## Commands (group/command, hex)
| Command | Reply | Meaning |
|---|---|---|
| 01/01 | empty, accepted | Ping |
| 01/02 | UTF-16LE "MOMENTUM M2 AEBT" | Name |
| 01/03 | 1, 0, 14 | Firmware 1.0.14 (CapTune: GET_SW_VERSION; modalias d010E) |
| 01/04 | 1, 0, 36 | Protocol version 1.0.36 |
| 01/05 | 4x u16 (value omitted) | Serial number (according to CapTune); it is the Bluetooth address: LAP high, LAP low, UAP, NAP |
| 01/06 | 1 | **EnterDfu, never send casually** (see DFU mode) |
| 01/07 | 60 zero bytes | Release info (empty) |
| 01/08 | 0 | Number of sub-devices |
| 01/09 | 0 | Connected sub-devices |
| 01/0E | no reply | Not a known command; the device was probably already in DFU mode |
| 07/01 | empty | Voice prompt mode, see write test |
| 12/01 | 09 0F 05 00 = 3849, 5 | Battery: probably 3849 mV; 5 = level (BlueZ showed 90 %); on the charger 4.21 V = level 6 |
| 12/02 | 0 / 3 | Charging state: 0 not on a charger, 3 fast charging (names from CapTune) |
| 17/01 | u16 | Read an ANC register, data: chip, register (see [ANC registers](../disasm/ANC-Registers.md)) |
| 17/02 | empty | Write an ANC register, data: chip, register, value. Reports success even if the write failed. |

Rejected: 00/00, 01/00, 01/0A-0D, 01/16, 06/38, 06/44, 0A/0F, 12/03, 17/09, 17/0B, 17/10, 07/05, 07/03, 0A/08.
The rest from 01/0F on is untested.

## Commands from CapTune 1.8.1 (for PXC 550 / MB 660)
CapTune uses Nautilus only for these "Everest" devices. The app treats the M2 AEBT as a
simple pair of headphones without settings. Of the write commands, only 07/01 was tested on the M2.

Test on the M2 (`captune_reads.py`): 12/01 and 12/02 return data; 07/05, 07/03 and 0A/08
are rejected (0x1001). No blinking, and the connection stayed up after closing.

| Read | Write (u16) | Meaning |
|---|---|---|
| 07/05 | 07/01 | Voice prompt mode |
| 07/03 | 07/02 | Prompt language |
| 12/01 | - | Battery (reply: 2x u16, the second is the level) |
| 12/02 | - | Charging state |
| 0A/08 | 0A/07 | Sound preset (0 off, 1 Club, 2 Movie, 3 Speech, 4 Director) |
| 0A/04 | 0A/03 | Call enhancement |
| 0A/0C | 0A/0B | Sidetone |
| 17/04, 17/06 | 17/05 | Noise cancelling status / level |

CapTune reads the upper nibble of the "type" field as status: 0x1001 = status 1 (no success).

## Write test on the M2
- 07/01 (Tone_SetAudioPromptsMode) with value 1: accepted (type 0x0001, empty reply), device stable.
- 07/01 with value 2: accepted and **effective**: voice prompts could be heard before, afterwards the device is
  silent (according to CapTune, tones would be expected). Value 1 probably switches back.
  Open: whether it survives a restart and whether other notification sounds are missing too.
- Values according to CapTune: 0 everything off, 1 voice, 2 tones only, 3 everything off temporarily.
- The M2 rejects reading via 07/05, so the current mode cannot be queried.

## Filter and DSP memory commands (static analysis, only 0C/01 and 0C/02 were sent)
Addresses are XAP word addresses.

| Command | Routine | Finding |
|---|---|---|
| 03/13, 10/08 | 016f75 | **Stores** 11 words for 8000 or 16000 Hz, probably in PSKey USR28/USR29 (flash). Other rates are ignored. |
| 03/14, 10/09 | 016f8b | Applies the filter for the current sample rate to all configured audio inputs |
| 03/15, 10/0A | 016f7f | Reads the filter for a sample rate (8000, 16000, 48000) |
| 03/16, 10/0B | 016f93 | Reads the filter for the current sample rate |
| 03/00/01, 0C/01 | 016e63 | Sends a 32-bit address to the DSP, the reply is a 32-bit value |
| 03/00/02, 0C/02 | 016e8e | Sends a 32-bit address and a 32-bit value to the DSP. No address check in this routine. |

- Interpretation: the IIR filter belongs to the **microphone path for calls**, not to music. 015126-015148 collects audio
  sources with hardware type 3 or 4 (codec or digital microphone in the CSR SDK), and there is no table for 44100 Hz.
- Defaults are in vm.app, 11 words each, probably enable, gain, b01, b02, a01, a02, b11, b12, a11, a12, DC block:

| Data address | Rate | Words (hex) |
|---|---|---|
| AE0F | 8000 | 0001 02f0 0c00 0000 0000 0000 0c34 00e7 0930 02f4 0000 |
| AE1A | 16000 | 0001 02f0 0c00 0000 0000 0000 0c34 00e7 0930 02f4 0000 |
| AE25 | 48000 | 0000 0400 0c34 00e7 0930 02f4 081b 03e6 0849 03bf 0001 |

- If this order and 10 fractional bits are right, the 8000 and 16000 Hz filters cut low frequencies, as is common for speech.
- Any music equalizer is therefore more likely in the DSP programs (`img1.kap`, `img2.kap`).

### Temperature
03/04 and 0E/01 (routine 016ea3) take one u16:
- 0x00FF: analog input, converted as 83 - reading / 9. Both constants come from PSKey USR36 (0x2AE) in the dump;
  without that key the firmware uses 71 and 15. 0x8001 means no sensor.
  Probably a thermistor at the battery, result in °C. `momentum info` uses this one.
  Device test on 2026-12-17: 26, plausible as °C. Open: accuracy and whether it rises while charging.
- Any other value: VM call 0xB6, probably the sensor inside the chip. Not used.

## DSP programs (static analysis, partly confirmed by reading)
`img1.kap` and `img2.kap` hold the DSP code. There is no disassembler for it here yet, so only byte patterns, immediates,
tables and call targets were evaluated. Everything was found offline unless marked as confirmed.

**Addresses:** file position in 16-bit words = 2 * program address + 0xD2 (first code block of `img1.kap`).
With this offset all 18 checked message handlers start directly after a return or jump; the next best offset fits only 6.

### Messages from the main program
A table at byte 0xB8EF of `img1.kap` pairs message number and program address:

| Message | Address | Message | Address | Message | Address |
|---|---|---|---|---|---|
| 6101 | 04B5 | 6107 | 051D | 6110 | 054A |
| 6102 | 04B9 | 6108 | 0526 | 6113 | 053C |
| 6103 | 0514 | 6109 | 04CF | 611A | 0554 |
| 6104 | 04DF | 610A | 04D9 | 611C | 04F7 |
| 6105 | 04BD | 610B | 18AB | 611E | 052F |
| 6106 | 04C8 | 610F | 04FA | 8007 / 8008 | 0CF5 / 0CFF |

- 6113 is sent by GetDm (03/00/01, 0C/01), 6110 by SetDm (03/00/02, 0C/02).
- 6119 is also in the table, with address 0.

### PSKeys used by the DSP
DSPn = PSKey 0x2258 + n. The main program addresses the same keys as 50 + n.

- **DSP10, DSP11:** 02/19 (read) and 02/20 (store calibration data) reach them as type 1, index 0 and 1 (016b2a, 016bae:
  key 60 + index). The DSP has both key numbers in a table with the handler 1587, which loads 40 values.
  Very likely the microphone calibration for calls, one key per microphone. Not music.
- **DSP16, DSP17:** no direct reference to either number in the main program or the DSP programs.
  - Two default blocks in the DSP data (bytes 0xBCE6 and 0xBD2A) contain the same three coefficient triples as both keys.
    So the DSP is the **probable** reader, but the routine is unknown. It is not 1115, see the equalizer banks below.
  - 02/19 and 02/20 with type 2 use key 63 + index, so index 3 and 4 would reach DSP16 and DSP17. An index above the
    number of audio inputs is only logged as an error, not rejected. This looks like a side effect, not the purpose.
  - Purpose unknown. A link to music or bass is not shown.
- **DSP20:** the DSP code contains this key number directly.

### Comparison of img1 and img2
Same size (83832 bytes), 4505 bytes differ, the code is identical. From byte 0xB310 on, the file consists of blocks
`[0200][length in words][address, 32 bit][24-bit words]`. Differences by DSP data address:

| Address | Size | Finding |
|---|---|---|
| 5E3B, 60E3 | 128 and 64 values | Same curve in two lengths, 0.62 to 0.83. Probably gains per frequency bin for 16 and 8 kHz speech. |
| FF7D02, FF8682 | 1022 and 510 values | Not decoded. Sizes fit the two tables above, so probably also call processing. |
| FF8B7C-FF8C1B | 24-bit values | Only the last bit differs, except for two small values. |
| FF9379 | EQ bank 2 | Call filter, see below |
| 68C3, FFAFFF | 1 word each | 2 / 3 and 1 / 2; the second is probably the image number |

So the differences are very likely two tunings for phone calls, **not music and not 44.1 / 48 kHz**.

**Selection:** the main program (0170A6) loads image 2 if the value read at 014715 / 0149F0 is 0x4A or 0x4B, otherwise
image 1. The read looks like PSKey USR2 (0x28C), perhaps a model variant. This key is not in the dumped settings,
but **image 2 was loaded** when read from the headphones on 2026-12-17 (`dsp_eq_read.py`, FFAFFF = 2). 014A17 can also
select the image by parameter.

### Equalizer banks in the DSP
22 banks of 28 words start at FF9341: gain, exponent, number of stages, then 5 x (b0, b1, b2, a1, a2), all halved.
Pointer tables: 6722 (banks 0-12) and 67F4 (banks 13-21). Banks 5-9 and 13-21 are flat.

- The DSP callback at 1115 computes key number - 0x2258 and uses it as index into 6722. So PSKey DSP*n* replaces
  bank *n* (0-12). How this fits the calibration data in DSP10 and DSP11 is open.
- Banks 0-3 and 10-12 have round corner frequencies at 8 or 16 kHz and a high-pass: call filters.
- **Bank 4 looks like a music EQ**, but no effect on music was found (see the tests below). Only 44.1 kHz gives round values. It is the same in both images, and its key DSP4 (0x225C)
  is not in the dumped settings, so the default below would apply.

| Stage | Type | Frequency | Effect |
|---|---|---|---|
| 1 | peak | 1700 Hz | -12 dB, plus -1 dB overall |
| 2 | peak | 7100 Hz | -12 dB |
| 3 | peak | 350 Hz | -12 dB |
| 4 | peak | 90 Hz | +4 dB, plus -7 dB overall |

Calculated curve at 44.1 kHz (filter only, not the sound at the ear):

| Hz | 20 | 50 | 90 | 150 | 350 | 500 | 1000 | 1700 | 4000 | 7100 | 10000 | 15000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dB | -8.0 | -7.8 | -4.3 | -8.4 | -22.1 | -13.6 | -17.0 | -20.3 | -15.7 | -22.4 | -12.2 | -8.7 |

- 90 Hz is about 13 dB above 1 kHz: partly a real boost (+4 dB), mostly because the mids are lowered.
- Open: how 48 kHz is handled. With the same coefficients all frequencies would move up by 9 percent.
- Correction: the earlier guess that 1115 also reads DSP16 and DSP17 does not hold, table 6722 ends at 12.

### How the DSP selects a bank
From file byte 0x10514 on, `img1.kap` holds call lists: `[count][function][arguments]`, 32-bit values with the low word
first, 0 ends a list. A list is addressed as E00000 + index; index 0 is file byte 0x105F0.

- **Mode table:** index 4DC, 9 modes with 13 lists each. The routine at 01E0 reads 4DC + 13 * mode + column.
  The mode is in DSP variable FF99CD; 017F stores it and then runs several columns, among them column 11.
- **Column 11 loads the EQ banks** through 1104 (structure, bank number). Structures 68A2 and FF98A2 are probably
  left and right for music:

| Mode | List | Banks for 68A2 / FF98A2 | Use |
|---|---|---|---|
| 2 | 460 | 3 / 3 | call |
| 3 | 358 | 1 / 0 | call |
| 4 | 220 | 3 / 2 | call |
| **5** | **FF1** (file byte 0x145B4) | **4 / 4** | selected during music, but see the listening test below |
| 8 | 105B | none | unknown |

- **The EQ is in a processing chain of mode 5:** its main list 2BD runs the chain at E3F, which calls the EQ function 1133
  for both structures.
- Mode 5 also registers the second table 67F4 (flat banks) with 2015. Handler 2019 would switch to it on message 611A
  with ID 1. All six calls of the 611A wrapper (017150) in the main program use ID 0 or 6, so no sender was found.
  Bank 4 was selected during playback.
- Not shown: where the main program requests mode 5.

**Read from the headphones** (2026-12-17, Bluetooth, read with [dsp_eq_read.py](dsp_eq_read.py)):

| State | Mode | Banks for 68A2 / FF98A2 |
|---|---|---|
| no music | 0 | 1 / 0, the start values from the firmware |
| music playing | **5** | **4 / 4** |

- The coefficients read from bank 4 give the curve calculated above.
- **Listening test on 2026-12-18, ANC off, Bluetooth** ([dsp_eq_write.py](dsp_eq_write.py)): bank 7 was filled with the
  same curve but 20 dB lower, and both pointers were set to it for 30 s. They still pointed there at the end, but
  **no change was audible**.
- **Filter memory during music on 2026-12-18, Bluetooth** (`dsp_eq_read.py --activity`): the first 12 words at 4180 and
  41A0 were zero in three passes, and the pointers in word 1 of both structures did not move. Together with the listening
  test: **this equalizer very likely does not process the music.** The explanation of the strong bass is open again.
  Condition variables in the same run: 63DD = 1, 63C4 = 0, 63C5 = 3, 6A2F = 0.
- **Why (static analysis):** every module in a chain has an ID and an on/off flag at 615F + ID. The chain runner (12C6)
  skips modules whose flag is 0. The equalizer has ID 2 (flag 6161), the other modules of chains E3F and E59 have 2C, 19
  and 37. Message 610F can set all flags; FF99E7 was 0 in the scan, so it was apparently not sent and the defaults of
  the mode apply (13F3, 4 words per mode from 6359).
- **Flags read during music on 2026-12-18** (`dsp_eq_read.py --modules`): on are 19, 27, 2C and 37, **the equalizer (02)
  is off**, and no mask was sent. So the factory equalizer is not the source of the strong bass.
- **Own equalizer works (2026-12-18, Bluetooth, reported by the listener):** `dsp_eq_write.py listen` fills bank 7, points
  both structures to it and sets flag 6161 to 1 with 0C/02. The effect was audible. Afterwards the script sets the flag
  to 0 and the pointers back to bank 4. Listening impression (one listener, a bass-heavy metal track): without the equalizer the bass booms badly, and
  at least "mild" (-4 dB at 90 Hz) is wanted. The setting survived a track change, and no click was heard when
  switching the equalizer or ANC. Open: whether it survives a pause or a restart.
- **Own bands (2026-12-18, Bluetooth, reported by the listener):** `on --band FORM:HZ:DB[:Q]` takes up to five peak or
  shelf filters and an optional `--preamp`. A setting with own bands ran on the headphones and `off` restored the
  factory state. Boosts have not been confirmed on the device. Filters near 20 to 30 Hz can be refused, because the
  24-bit rounding lifts the curve above 0 dB; a preamp of about -1 dB helps.
- The modules that are on in these chains, read from the code and not yet from the device: 18FA (2C) and 1CB9 (19) end
  in the gain loop at 20B8, and 174C (37) copies or mixes buffers (20C2). No filter was found among them. Where 27 is
  used is open.
- The scan (`dsp_eq_read.py --scan`) showed changing read and write positions at 68DE and FF98E6, so audio does run
  through the buffers of mode 5.
- 0C/02 takes address and value, each high word first. Every write to bank 7 and the two pointers was read back correctly.
- 0C/01 takes the address as two words, high word first. The reply is high word, low word and 2.

## Full command list
`commands_secomparser.txt`: names and numbers from `secomparser.dll` (Sennheiser Updater 2.1.2701),
created with `extract_commands.py` from objdump output. The library is meant for office headsets;
the M2 probably knows only part of it. [COMMANDS.md](../disasm/COMMANDS.md) lists what its firmware contains.
args: h=u8 value, t=u16, j=u32.

## Sources
CapTune 1.8.1-722 (apkmirror), decompiled: EverestStack, EverestTransmission, EverestReception

Gadgetbridge (AGPL-3.0), SennheiserMomentum3Protocol.kt / SennheiserMomentum3Support.kt
https://codeberg.org/Freeyourgadget/Gadgetbridge
