# MOMENTUM M2 AEBT 1.0.14: ANC registers

Addresses are word addresses in the SamXAP2 project. The older [ANC analysis](ANC.md) uses byte addresses. The register mapping is a static analysis. Results from the device are marked as such.

## ANC switch

Confirmed by ear on an M2 with firmware 1.0.14 on 2026-12-17: with 0x03 in EVAL (0x3D) on both chips, ANC is off.

| State | 0x3D on 0x8E and 0x8C | 0x14 |
|---|---|---|
| ANC on (original value) | 00 | 9F, unchanged |
| ANC off | 03 | 9F, unchanged |
| Bass (only channel L muted) | 02 | 9F, unchanged |

The CLI sets these states with `./momentum anc on`, `anc bass` and `anc off`, without automatic restore. It neither reads nor writes 0x14 while doing so. `anc status` names the current state. These commands have been tested on the headphones over USB and Bluetooth.

Values are written with 17/02 (chip, 0x3D, value) and then read back with 17/01, because 17/02 reports success even if the write failed internally. The test on the device used `./momentum anc test-mute`, so it lasted about ten seconds. EVAL was 0x03, ANC_MODE 0x9F and PWR_READ 0x3F in all 20 samples. Afterwards both chips were back at 0x00. See the [output](measurements/2026-12-17_anc-test-mute.txt), translated to English; its first line with the connection type is missing.

**Why 0xDF in 0x14 was not enough (interpretation):** In a second USB measurement the value stayed in place for ten seconds in all 20 samples, so the firmware did not visibly overwrite it. But MIX_ENABLE (bit 4) is still set in 0xDF. In the [hybrid example, fig. 106](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=85), one chip serves one ear: the inner microphone (feedback) runs through OP2 and HPH_MUX, the outer microphone (feedforward) through the mixer input. There, 0xDF only disconnects the inner microphone (probably the other way round in the M2, see below), while 0x03 in EVAL mutes both microphone amplifiers. The wiring of the M2 has not been checked.

**Listening impression (one listener, no level matching):** Music keeps playing with ANC off, with much more bass and volume. With ANC it sounds cut off in comparison. Interpretation: through the inner microphone, the feedback loop also attenuates low notes of the music. If the firmware boosts the bass to compensate, the boost is fully audible without ANC.

**Single channels:** With 0x02 (`anc test-mute-l`, MICL) the full bass is there, judged by ear. R and L are channels of each chip, not the ears. Interpretation: in the M2, L is the inner microphone and R the outer one, the reverse of the example circuit. The inner microphone would then run through the mixer input, and 0xDF would only have disconnected the outer one. That would explain why no clear difference was audible.

Tested with the persistent commands:
- USB and Bluetooth both work
- Unplugging USB: ANC stays off
- Restart: ANC is on again. Matching this, 01680A and 016810 clear both bits during power-up

Open:
- Longer use and phone calls with ANC off
- Listening impression with 0x01 (`anc test-mute-r`) and the remaining noise reduction with 0x02

## Identification

The ams AS3415/AS3435 family fits best. The two entries after the register table are 0x8E and 0x8C. The firmware loads them via BC71 plus index, for example at 016831 and 016883. They match both write addresses in the [datasheet, p. 59](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=59). In 7-bit notation these are 0x47 and 0x46. The routines 016664 and 016673 fit I²C transfers. The name of VM call 0x98 is still unconfirmed.

Sennheiser describes [NoiseGard Hybrid with four microphones](https://assets.sennheiser.com/global-downloads/file/5215/M2_AEBT_FR_A04.pdf#page=32). The [hybrid example in fig. 106](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=85) uses two AS3435. That makes them a plausible choice. A photo of the chip markings or a parts list for this board revision is missing.

## Registers

The masks come from vm.app, starting at byte 0x4737E (data address BC49). Each entry consists of two big-endian words. 016694 compares the upper byte of the first word and reads the mask from the upper byte of the second. The lower byte of the first word is listed here as the table value. It is not a measurement: 016860 writes these values during power-up if no stored configuration exists. The values for 0x30 and 0x31 can come from a separate calibration. The mask is used by the firmware for its comparison and does not mean that writing is safe. The [register descriptions on pp. 67-82](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=67) apply to both models.

> **Warning:** Do not write 0x3F. Its bits 1:0 select the OTP mode, and the value 3 means BURN, which programs the chip permanently. The firmware mask lets this value through.

| Hex | Table value | Mask | Function according to the datasheet |
|---|---|---|---|
| 10 | 80 | 3F | Left microphone gain, profile 2 |
| 11 | 00 | BF | Right microphone gain, profile 2 and profile selection |
| 12 | 80 | 3F | Left microphone gain, profile 3 |
| 13 | 00 | BF | Right microphone gain, profile 3 and profile selection |
| 14 | 9F | FF | ANC_MODE: signal source, mixing, amplifiers |
| 15 | 00 | FF | MONITOR_MODE: signal path in monitor mode |
| 16 | 80 | 7F | PBO_MODE: signal path in playback only mode |
| 17 | 00 | FF | ECO: power saving functions |
| 20 | D9 | 09 | SYSTEM: system control and register access |
| 21 | 3F | 00 | PWR_READ: status of the audio blocks |
| 30 | 85 | BF | ANC_L: left microphone gain |
| 31 | 81 | BF | ANC_R: right microphone gain |
| 32 | 00 | 3F | MIC_MON_L: left monitor level |
| 33 | 00 | 3F | MIC_MON_R: right monitor level |
| 34 | 00 | FF | MODE_1: supply and shutdown of the audio blocks |
| 35 | 82 | 8F | MODE_2: input and output mode, I²C |
| 3D | 00 | BF | EVAL: monitor mode and muting |
| 3E | 00 | 08 | CONFIG_1: OTP clock source |
| 3F | 00 | 3F | CONFIG_2: bank selection, test and OTP control |

## Disconnecting the ANC source with 0x14

Routine 0166ED only changes bits 7 and 6 of register 0x14. According to the [datasheet, p. 72](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=72), this field selects the ANC source. Field value 3 disconnects it. The line and mixer signals can keep running if configured that way. The field value is not a complete register value.

- 01673C selects 3 and then shuts down further audio blocks.
- 016795 also selects 3. In the same sequence, 0167F5 selects 2 (OP2) again. 0167FB unmutes the line input.
- 01668E checks bit 5 of 0x21. This is the "power-up complete" flag.

17/01 can trigger preparatory writes. 17/02 is a general register access. Neither command is a dedicated ANC switch.

## Measurements over time and microphone muting

In the USB measurement on the M2, both addresses returned PWR_READ 0x3F and ANC_MODE 0x9F. After switching to 0xDF, the immediate read-back confirmed the value, but the listener noticed no clear difference.

After the readiness check, `./momentum --usb anc test` shows an initial value per chip, one sample about every second and a final check after restoring. The three registers are read one after the other. Short changes between samples remain invisible. The time stamp marks the end of each sample. If 0x9F shows up again during the test, the register went back to its original value, which does not reveal the cause. A stable 0xDF only proves the source selection that was read. If a value deviates, the CLI does not force the test value again.

In the [datasheet, p. 80](https://docs.rs-online.com/a29c/A700000006921277.pdf#page=80), EVAL (0x3D) bit 3 is the monitor mode. Bits 1 and 0 are MICL_MUTE and MICR_MUTE. "mic mute none" only means that both bits are cleared. This is about the microphone amplifiers of the ANC chips, not about muting the Bluetooth call microphone.

| SamXAP2 call sites | Observation |
|---|---|
| 01676D, 016773 | Set both mute bits in the shutdown path |
| 0167EB, 0167F1 | Set both bits before OP2 is selected |
| 01680A, 016810 | Clear both bits after MIX_ENABLE is set |

The routines 0166D2 and 0166DF set and clear single bits via 0166BE. Only `anc on`, `bass`, `off` and the three `test-mute` commands write 0x3D. The test commands require 0x00 on both chips, set 0x03, 0x01 or 0x02 for about ten seconds and then verify that 0x00 is restored. They only read 0x14, but the firmware may itself perform preparatory writes when 0x14 is read.
