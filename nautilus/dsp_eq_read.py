#!/usr/bin/env python3
"""Read the active DSP mode and music equalizer of the MOMENTUM M2 AEBT (firmware 1.0.14 only).

  dsp_eq_read.py                    show the planned reads, send nothing
  dsp_eq_read.py --send [--bt|--usb]  read from the headphones, best while music is playing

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
ALLOWED = {VERSION, IMAGE, MODE, *CHANNELS.values(), *range(BANKS, BANKS + BANK_WORDS * BANK_COUNT)}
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


def run(link):
    check_model(link)
    version = read(link, VERSION)
    if version != int.from_bytes(VERSION_TEXT, "big"):
        raise Error(f"address check failed: read {version:06X} at {VERSION:06X}. Stopped.")
    print(f"Connection  {link.label}, address check passed", flush=True)
    print(f"DSP image   {read(link, IMAGE)}")
    mode = read(link, MODE)
    print(f"DSP mode    {mode}" + (" (expected for music)" if mode == 5 else ""), flush=True)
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
    way = ap.add_mutually_exclusive_group()
    way.add_argument("--usb", dest="way", action="store_const", const="usb", help="use USB only")
    way.add_argument("--bt", dest="way", action="store_const", const="bt", help="use Bluetooth only")
    args = ap.parse_args()
    if not args.send:
        print("Nothing sent. Planned reads with 0C/01:")
        for label, address in (("version check", VERSION), ("image", IMAGE), ("mode", MODE),
                               *((f"channel {n}", a) for n, a in CHANNELS.items())):
            print(f"  {address:06X}  {label}")
        print(f"  then the {BANK_WORDS} words of each active bank, and mode and channels again")
        return
    link = None
    try:
        link = m["connect"](args.way)
        run(link)
    except KeyboardInterrupt:
        sys.exit("Interrupted.")
    except (Error, OSError) as e:
        sys.exit(f"Error: {e}")
    finally:
        if link:
            link.close()


if __name__ == "__main__":
    main()
