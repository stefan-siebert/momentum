#!/usr/bin/env python3
"""Read the active DSP mode and music equalizer of the MOMENTUM M2 AEBT (firmware 1.0.14 only).

  dsp_eq_read.py                    show the planned reads, send nothing
  dsp_eq_read.py --send [--bt|--usb]  read from the headphones, best while music is playing
  dsp_eq_read.py --modules --send     show which processing modules are switched on
  dsp_eq_read.py --scan --send        read the DSP variables of mode 5 twice, to find the path of the music
  dsp_eq_read.py --activity --send    check whether the equalizer is processing a signal

Only sends 0C/01 (Dsp_GetDm) for the fixed addresses below, plus 01/02 and 01/03 to check the model.
There is no write command in here. It worked on one pair over Bluetooth.
Take the headphones off first anyway.
Background: NOTES.md, "Equalizer banks in the DSP".
"""
import argparse
import cmath
import math
import runpy
import sys
import time
from pathlib import Path

m = runpy.run_path(str(Path(__file__).resolve().parent.parent / "momentum"))
Error, Rejected, u16, words = m["Error"], m["Rejected"], m["u16"], m["words"]

GET_DM = (0x0C, 1)
VERSION, VERSION_TEXT = 0xFFAFD5, b"P01"  # start of the DSP version string, checks the address format
IMAGE, MODE = 0xFFAFFF, 0xFF99CD
CHANNELS = {"A": 0x0068A2, "B": 0xFF98A2}  # first word: pointer to the active bank
BANKS, BANK_WORDS, BANK_COUNT = 0xFF9341, 28, 22
MUSIC_BANK = 4
# Filter memory starts where word 2 of each structure points in the firmware
STATES = {"A": 0x004180, "B": 0x0041A0}
STATE_WORDS = 12
# Variables tested by the conditions in the main list of mode 5 (meaning unknown)
CONDITIONS = (0x0063DD, 0x0063C4, 0x0063C5, 0x006A2F)
PASSES = 3
ACTIVITY = {"conditions": CONDITIONS,
            **{f"structure {n}": tuple(range(a, a + 5)) for n, a in CHANNELS.items()},
            **{f"filter memory {n}": tuple(range(a, a + STATE_WORDS)) for n, a in STATES.items()}}
# Plain RAM variables used by the call lists of mode 5: settings, list heads and structures. No hardware registers.
SCAN = (range(0x006120, 0x006160), range(0x0063B9, 0x006430), range(0x006525, 0x006560), range(0x006580, 0x006598),
        range(0x0068A2, 0x0068B0), range(0x0068C8, 0x006960), range(0x0069CD, 0x0069EC), range(0x006A14, 0x006A30),
        range(0xFF97E4, 0xFF97F8), range(0xFF987A, 0xFF9890), range(0xFF98A2, 0xFF98B0), range(0xFF98CC, 0xFF9945),
        range(0xFF9976, 0xFF99A0), range(0xFF99CD, 0xFF99EC))
SCAN_PASSES = 2
# On/off flag per module ID. The chain runner at 12C6 skips a module whose flag is 0.
FLAGS, FLAG_COUNT, MASK_SENT = 0x00615F, 0x37, 0xFF99E7
MODULES = {0x2C: "18FA", 0x02: "1133 equalizer", 0x19: "1CB9", 0x37: "174C"}  # chains E3F and E59 of mode 5
ALLOWED = {VERSION, IMAGE, MODE, *CHANNELS.values(), *range(BANKS, BANKS + BANK_WORDS * BANK_COUNT),
           *(a for group in ACTIVITY.values() for a in group),
           *(a for group in SCAN for a in group),
           MASK_SENT, *range(FLAGS, FLAGS + FLAG_COUNT + 1)}
GAP = 0.05
RATES = (44100, 48000)
CURVE = (20, 50, 90, 150, 350, 500, 1000, 1700, 4000, 7100, 10000, 15000)


def build(address, sender):
    if address not in ALLOWED:
        raise Error(f"address {address:06X} is not allowed")
    # 32-bit value: high word first, each word little endian
    p = u16(GET_DM[0]) + u16(GET_DM[1]) + u16(address >> 16) + u16(address & 0xFFFF)
    return b"\xeb\xfe" + u16(1) + u16(sender) + u16(0) + u16(len(p)) + u16(m["crc8"](p)) + p


def read(link, address):
    time.sleep(GAP)
    link.send(build(address, link.sender))
    end = time.monotonic() + m["TIMEOUT"]
    while (left := end - time.monotonic()) > 0:
        for raw in link.receive(left):
            frame = m["parse"](raw)
            if not frame or frame[1] != GET_DM:
                continue
            if frame[0]:
                raise Rejected("the headphones rejected 0C/01")
            data = words(frame[2])
            # Expected from the firmware: high word, low word, 2
            if len(frame[2]) != 6 or data[2] != 2:
                raise Error(f"unexpected reply for {address:06X}: {frame[2].hex(' ')}")
            return (data[0] << 16 | data[1]) & 0xFFFFFF
    raise Error(f"no reply for {address:06X}. The DSP is probably not running (is music playing?)")


def fraction(v):
    return (v - (1 << 24) if v >> 23 else v) / 2 ** 23


def decode(raw):
    """28 words -> gain and list of (b0, b1, b2, a1, a2)."""
    exponent, stages = raw[1], raw[2]
    if len(raw) != BANK_WORDS or exponent > 8 or stages > 5:
        raise Error("the data does not look like an equalizer bank")
    return (fraction(raw[0]) * 2 ** exponent,
            [tuple(2 * fraction(v) for v in raw[3 + 5 * i:8 + 5 * i]) for i in range(stages)])


def level(gain, stages, freq, rate):
    z = cmath.exp(-2j * math.pi * freq / rate)
    h = gain
    for b0, b1, b2, a1, a2 in stages:
        h *= (b0 + b1 * z + b2 * z * z) / (1 + a1 * z + a2 * z * z)
    return 20 * math.log10(max(abs(h), 1e-9))


def bank_number(pointer):
    number, rest = divmod(pointer - BANKS, BANK_WORDS)
    return number if not rest and 0 <= number < BANK_COUNT else None


def check_model(link):
    product = m["request"](link, m["PRODUCT"]).decode("utf-16le", errors="replace").split("\0")[0]
    if product != m["NAME"] or m["request"](link, m["FIRMWARE"]) != bytes.fromhex("010000000e00"):
        raise Error("only for the MOMENTUM M2 AEBT with firmware 1.0.14")


def activity(link):
    """Read the same words several times. Changing filter memory means the equalizer is running."""
    passes = [{a: read(link, a) for group in ACTIVITY.values() for a in group} for _ in range(PASSES)]
    for name, group in ACTIVITY.items():
        print(f"\n{name}")
        for a in group:
            values = [p[a] for p in passes]
            print(f"  {a:06X}  " + " ".join(f"{v:06X}" for v in values) + ("  changes" if len(set(values)) > 1 else ""))
    print()
    for name in STATES:
        group = ACTIVITY[f"filter memory {name}"]
        if any(p[a] != passes[0][a] for p in passes for a in group):
            print(f"Channel {name}: filter memory changes, the equalizer is processing a signal")
        elif any(passes[0][a] for a in group):
            print(f"Channel {name}: filter memory is not empty but stands still")
        else:
            print(f"Channel {name}: filter memory is empty, the equalizer is not processing a signal")


def scan(link):
    """Address, value in each pass, and * if it changed."""
    addresses = [a for group in SCAN for a in group]
    passes = []
    for n in range(SCAN_PASSES):
        print(f"Pass {n + 1} of {SCAN_PASSES}, {len(addresses)} words ...", file=sys.stderr, flush=True)
        passes.append({a: read(link, a) for a in addresses})
    for a in addresses:
        values = [p[a] for p in passes]
        print(f"{a:06X} " + " ".join(f"{v:06X}" for v in values) + (" *" if len(set(values)) > 1 else ""))


def modules(link):
    flags = [read(link, FLAGS + i) for i in range(FLAG_COUNT + 1)]
    print(f"Mask sent by the main program: {'yes' if read(link, MASK_SENT) else 'no, defaults of the mode apply'}")
    print("Modules on: " + (" ".join(f"{i:02X}" for i, v in enumerate(flags) if v) or "none"))
    for i, name in MODULES.items():
        print(f"  {i:02X}  {name:<15} {'on' if flags[i] else 'off'}")


def run(link, show=None):
    check_model(link)
    version = read(link, VERSION)
    if version != int.from_bytes(VERSION_TEXT, "big"):
        raise Error(f"address check failed: read {version:06X} at {VERSION:06X}. Stopped.")
    print(f"Connection  {link.label}, address check passed", flush=True)
    print(f"DSP image   {read(link, IMAGE)}")
    mode = read(link, MODE)
    print(f"DSP mode    {mode}" + (" (expected for music)" if mode == 5 else ""), flush=True)
    if show:
        show(link)
        if read(link, MODE) != mode:
            print("The mode changed while reading. Please repeat.")
        return
    pointers = {}
    for name, address in CHANNELS.items():
        pointers[name] = read(link, address)
        number = bank_number(pointers[name])
        print(f"Channel {name}   " + (f"bank {number}" if number is not None
                                    else f"unknown bank pointer {pointers[name]:06X}"), flush=True)
    for pointer in sorted(set(pointers.values())):
        number = bank_number(pointer)
        if number is None:
            continue
        gain, stages = decode([read(link, pointer + i) for i in range(BANK_WORDS)])
        print(f"\nBank {number}: gain {20 * math.log10(max(abs(gain), 1e-9)):.1f} dB, {len(stages)} stages")
        print("      Hz " + "".join(f"{f:>7}" for f in CURVE))
        for rate in RATES:
            print(f"dB @{rate // 100 / 10:g}k".ljust(9)
                  + "".join(f"{level(gain, stages, f, rate):7.1f}" for f in CURVE))
    if read(link, MODE) != mode or any(read(link, a) != pointers[n] for n, a in CHANNELS.items()):
        print("\nThe mode or bank changed while reading, so the values may be mixed. Please repeat.")
    elif mode == 5 and all(bank_number(p) == MUSIC_BANK for p in pointers.values()):
        print(f"\nConfirmed: mode 5 with bank {MUSIC_BANK} on both channels.")
    else:
        print(f"\nNot the expected music state (mode 5, bank {MUSIC_BANK} on both channels).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--send", action="store_true", help="really read from the headphones")
    what = ap.add_mutually_exclusive_group()
    what.add_argument("--modules", action="store_true", help="show which processing modules are switched on")
    what.add_argument("--scan", action="store_true", help="read the DSP variables of mode 5 twice")
    what.add_argument("--activity", action="store_true", help="check whether the equalizer is processing a signal")
    way = ap.add_mutually_exclusive_group()
    way.add_argument("--usb", dest="way", action="store_const", const="usb", help="use USB only")
    way.add_argument("--bt", dest="way", action="store_const", const="bt", help="use Bluetooth only")
    args = ap.parse_args()
    if not args.send:
        print("Nothing sent. Planned reads with 0C/01:")
        for label, address in (("version check", VERSION), ("image", IMAGE), ("mode", MODE),
                               *((f"channel {n}", a) for n, a in CHANNELS.items())):
            print(f"  {address:06X}  {label}")
        if args.modules:
            print(f"  instead of the channels: {FLAGS:06X}-{FLAGS + FLAG_COUNT:06X} and {MASK_SENT:06X}")
            return
        if args.scan:
            print(f"  instead of the channels, {SCAN_PASSES} times, {sum(map(len, SCAN))} words each:")
            print("\n".join(f"  {g[0]:06X}-{g[-1]:06X}" for g in SCAN))
            return
        if args.activity:
            print(f"  instead of the channels, {PASSES} times:")
            for label, group in ACTIVITY.items():
                print("  " + " ".join(f"{a:06X}" for a in group) + f"  {label}")
            return
        print(f"  then the {BANK_WORDS} words of each active bank, and mode and channels again")
        return
    link = None
    try:
        link = m["connect"](args.way)
        run(link, modules if args.modules else scan if args.scan else activity if args.activity else None)
    except KeyboardInterrupt:
        sys.exit("Interrupted.")
    except (Error, OSError) as e:
        sys.exit(f"Error: {e}")
    finally:
        if link:
            link.close()


if __name__ == "__main__":
    main()
