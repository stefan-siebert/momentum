#!/usr/bin/env python3
"""Equalizer experiment for the MOMENTUM M2 AEBT (firmware 1.0.14 only).

Result on one pair: writing works, but NO EFFECT on the music was audible, not even with "quiet".

  dsp_eq_write.py probe               write one unused word, read it back, restore it
  dsp_eq_write.py load mild           fill the unused bank 7, the sound does not change
  dsp_eq_write.py listen mild         fill bank 7, switch to it, switch back after 30 s
  dsp_eq_write.py restore             switch back to the factory bank 4

Nothing is sent without --send. Presets: mild, medium, strong, and quiet (factory curve, but 20 dB
lower everywhere, to hear whether the bank is in use at all).
EXPERIMENTAL: 0C/02 (Dsp_SetDm) writes to DSP memory and does not check the address.
This script only writes to bank 7 and to the two bank pointers. It does not write to flash.
Take the headphones off and turn the volume down before switching. Music must be playing.
Background: NOTES.md, "Equalizer banks in the DSP".
"""
import argparse
import hashlib
import math
import runpy
import signal
import sys
import time
from pathlib import Path

r = runpy.run_path(str(Path(__file__).resolve().parent / "dsp_eq_read.py"))
m, read, decode, level = r["m"], r["read"], r["decode"], r["level"]
Error, u16 = r["Error"], r["u16"]

SET_DM = (0x0C, 2)
WORDS = r["BANK_WORDS"]
FACTORY, OWN = (r["BANKS"] + n * WORDS for n in (4, 7))
POINTERS = tuple(r["CHANNELS"].values())
FACTORY_SHA256 = "156a1bc2d0d24a8375ecc5a9109d578aac5e737360eacc21e36dcf2d426b5a31"
MUSIC_MODE = 5
PROBE_ADDRESS, PROBE_VALUE = OWN + WORDS - 1, 0x123456  # last word of stage 5, which is not in use
WRITE_TIMEOUT = 1.0

# The factory stage 4 is +4 dB at 90 Hz and -7 dB overall. Only this stage is replaced.
PRESETS = {"mild": 0, "medium": -3, "strong": -6}  # dB at 90 Hz instead of +4
FREQ, Q, OVERALL, DESIGN_RATE = 90, 0.7, -7, 44100
QUIET = "quiet"
QUIET_FACTOR = 0.1  # -20 dB
LOUDER_LIMIT = 0.05  # dB, for rounding only


def build(address, value, sender):
    if address in POINTERS:
        if value not in (FACTORY, OWN):
            raise Error(f"pointer value {value:06X} is not allowed")
    elif not OWN <= address < OWN + WORDS:
        raise Error(f"writing to {address:06X} is not allowed")
    if not 0 <= value < 1 << 24:
        raise Error("value is not a 24-bit word")
    # Address and value: high word first, each word little endian
    p = u16(SET_DM[0]) + u16(SET_DM[1]) + b"".join(u16(v) for x in (address, value) for v in (x >> 16, x & 0xFFFF))
    return b"\xeb\xfe" + u16(1) + u16(sender) + u16(0) + u16(len(p)) + u16(m["crc8"](p)) + p


def write(link, address, value):
    """Write one word and read it back. A missing reply is fine if the value arrived."""
    time.sleep(r["GAP"])
    link.send(build(address, value, link.sender))
    end = time.monotonic() + WRITE_TIMEOUT
    replied = False
    while not replied and (left := end - time.monotonic()) > 0:
        for raw in link.receive(left):
            frame = m["parse"](raw)
            if frame and frame[1] == SET_DM:
                if frame[0]:
                    raise r["Rejected"]("the headphones rejected 0C/02")
                replied = True
    got = read(link, address)
    if got != value:
        raise Error(f"wrote {value:06X} to {address:06X}, but read {got:06X}")
    return replied


def word(v):
    raw = round(v / 2 * 2 ** 23)
    if not -(1 << 23) <= raw < 1 << 23:
        raise Error("coefficient out of range")
    return raw & 0xFFFFFF


def bass_stage(gain):
    a, w = 10 ** (gain / 40), 2 * math.pi * FREQ / DESIGN_RATE
    alpha, k = math.sin(w) / 2 / Q, 10 ** (OVERALL / 20)
    a0, c = 1 + alpha / a, -2 * math.cos(w)
    return [k * (1 + alpha * a) / a0, k * c / a0, k * (1 - alpha * a) / a0, c / a0, (1 - alpha / a) / a0]


def make_bank(factory, preset):
    if preset == QUIET:  # scale b0, b1, b2 of stage 4
        return (factory[:18] + [word(2 * r["fraction"](v) * QUIET_FACTOR) for v in factory[18:21]] + factory[21:])
    return factory[:18] + [word(v) for v in bass_stage(PRESETS[preset])] + factory[23:]


def check_bank(factory, bank):
    """Refuse unstable filters and anything louder than the factory curve."""
    old, new = decode(factory), decode(bank)
    for *_, a1, a2 in new[1]:
        if not (abs(a2) < 1 and abs(a1) < 1 + a2):
            raise Error("unstable filter refused")
    for rate in r["RATES"]:
        for i in range(400):
            f = 5 * (rate / 2 / 5) ** (i / 399)
            if level(*new, f, rate) > level(*old, f, rate) + LOUDER_LIMIT:
                raise Error(f"filter refused: louder than the factory setting at {f:.0f} Hz")


def read_bank(link, start):
    return [read(link, start + i) for i in range(WORDS)]


def check_state(link):
    """Model, address format and music mode. Returns the two bank pointers."""
    r["check_model"](link)
    if read(link, r["VERSION"]) != int.from_bytes(r["VERSION_TEXT"], "big"):
        raise Error("address check failed")
    check_mode(link)
    return [read(link, p) for p in POINTERS]


def check_mode(link):
    mode = read(link, r["MODE"])
    if mode != MUSIC_MODE:
        raise Error(f"DSP mode is {mode}, not {MUSIC_MODE}. Please play music")


def prepare(link):
    """Only continue from the untouched factory state. Returns bank 4."""
    if check_state(link) != [FACTORY, FACTORY]:
        raise Error("bank 4 is not active on both channels. If bank 7 is still active, run restore")
    factory = read_bank(link, FACTORY)
    if hashlib.sha256(b"".join(v.to_bytes(3, "big") for v in factory)).hexdigest() != FACTORY_SHA256:
        raise Error("bank 4 differs from the known factory values")
    return factory


def probe(link):
    prepare(link)
    old = read(link, PROBE_ADDRESS)
    print(f"{PROBE_ADDRESS:06X} is {old:06X}, writing {PROBE_VALUE:06X}", flush=True)
    try:
        replied = write(link, PROBE_ADDRESS, PROBE_VALUE)
        print(f"Read back {PROBE_VALUE:06X}: writing works ({'with' if replied else 'without'} a reply to 0C/02)")
    finally:
        write(link, PROBE_ADDRESS, old)
        print(f"Old value {old:06X} restored")


def load(link, preset):
    factory = prepare(link)
    bank = make_bank(factory, preset)
    check_bank(factory, bank)
    for i, value in enumerate(bank):
        write(link, OWN + i, value)
    if read_bank(link, OWN) != bank:
        raise Error("bank 7 is not complete")
    print(f"Bank 7 filled with '{preset}' and verified")
    print("      Hz " + "".join(f"{f:>7}" for f in r["CURVE"]))
    for name, b in (("factory", factory), (preset, bank)):
        print(name.ljust(9) + "".join(f"{level(*decode(b), f, DESIGN_RATE):7.1f}" for f in r["CURVE"]))
    sys.stdout.flush()


def restore(link):
    """Point both channels back to bank 4. Other banks, for example during a call, stay as they are."""
    failed = []
    for pointer in POINTERS:
        for _ in range(3):
            try:
                if read(link, pointer) == OWN:
                    write(link, pointer, FACTORY)
                break
            except (Error, OSError) as e:
                error = e
        else:
            failed.append(str(error))
    if failed:
        raise Error("could not switch back: " + "; ".join(failed)
                    + ". Stop the music and switch the headphones off")


def listen(link, preset, seconds):
    load(link, preset)
    try:
        check_mode(link)
        for pointer in POINTERS:
            write(link, pointer, OWN)
        print(f"Bank 7 is active for {seconds} s, Ctrl+C ends it early", flush=True)
        time.sleep(seconds)
        check_mode(link)
        now = [read(link, p) for p in POINTERS]
        if now == [OWN, OWN]:
            print("Bank 7 was still selected on both channels at the end")
        else:
            print("The headphones changed the bank in the meantime: " + ", ".join(f"{p:06X}" for p in now))
    finally:
        handlers = [(s, signal.signal(s, signal.SIG_IGN)) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]
        try:
            restore(link)
        finally:
            for s, handler in handlers:
                signal.signal(s, handler)
    print("Bank 7 is no longer active")


def interrupt(signum, frame):
    raise KeyboardInterrupt


def seconds(text):
    value = int(text)
    if not 5 <= value <= 120:
        raise argparse.ArgumentTypeError("5 to 120")
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("probe", "load", "listen", "restore"))
    ap.add_argument("preset", nargs="?", choices=(*PRESETS, QUIET))
    ap.add_argument("--send", action="store_true", help="really write to the headphones")
    ap.add_argument("--seconds", type=seconds, default=30, help="listening time, 5 to 120 (default 30)")
    way = ap.add_mutually_exclusive_group()
    way.add_argument("--usb", dest="way", action="store_const", const="usb", help="use USB only")
    way.add_argument("--bt", dest="way", action="store_const", const="bt", help="use Bluetooth only")
    args = ap.parse_args()
    if (args.action in ("load", "listen")) != bool(args.preset):
        ap.error("load and listen need a preset, probe and restore take none")
    if not args.send:
        print("Nothing sent. Planned writes with 0C/02, each one read back:")
        if args.action == "probe":
            print(f"  {PROBE_ADDRESS:06X}  {PROBE_VALUE:06X}, then the old value again")
        if args.preset:
            print(f"  {OWN:06X}-{OWN + WORDS - 1:06X}  bank 7: copy of bank 4, "
                  + ("20 dB lower everywhere" if args.preset == QUIET
                     else f"{PRESETS[args.preset]} dB instead of +4 dB at {FREQ} Hz"))
        if args.action == "listen":
            print("".join(f"  {p:06X}  {OWN:06X} (bank 7)\n" for p in POINTERS) + f"  after {args.seconds} s:")
        if args.action in ("listen", "restore"):
            print("\n".join(f"  {p:06X}  {FACTORY:06X} (bank 4)" for p in POINTERS))
        return
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, interrupt)
    link = None
    try:
        link = m["connect"](args.way)
        print(f"Connection  {link.label}", flush=True)
        if args.action == "probe":
            probe(link)
        elif args.action == "load":
            load(link, args.preset)
        elif args.action == "listen":
            listen(link, args.preset, args.seconds)
        else:
            check_state(link)
            restore(link)
            print("Bank 7 is not active")
    except KeyboardInterrupt:
        sys.exit("Interrupted. Bank 7 is not active.")
    except (Error, OSError) as e:
        sys.exit(f"Error: {e}")
    finally:
        if link:
            link.close()


if __name__ == "__main__":
    main()
