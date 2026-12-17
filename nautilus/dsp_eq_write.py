#!/usr/bin/env python3
"""Own music equalizer for the MOMENTUM M2 AEBT (firmware 1.0.14 only), as an experiment.

  dsp_eq_write.py on mild             switch the equalizer on with this preset and leave it on
  dsp_eq_write.py off                 equalizer off, back to the factory state
  dsp_eq_write.py status              show whether the own equalizer is on
  dsp_eq_write.py listen mild         like on, but undo after 30 s
  dsp_eq_write.py load mild           only fill the unused bank 7, the sound does not change
  dsp_eq_write.py probe               write one unused word, read it back, restore it

The setting is only in the memory of the DSP. It is probably lost when the music pauses, a call
comes in or the headphones restart; then run "on" again.

Nothing is sent without --send. Presets cut the bass at 90 Hz: mild (-4 dB), medium (-7 dB),
strong (-10 dB). "quiet" lowers everything by 20 dB, to hear whether the equalizer works at all.

The factory leaves the equalizer switched off during music. Result on one pair over Bluetooth:
selecting another bank alone is inaudible, switching the equalizer on with it works.
EXPERIMENTAL: 0C/02 (Dsp_SetDm) writes to DSP memory and does not check the address.
This script only writes to bank 7, the two bank pointers and the on/off flag of the equalizer.
It does not write to flash. Take the headphones off and turn the volume down before switching.
Music must be playing. Background: NOTES.md, "Equalizer banks in the DSP".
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
FLAG = r["FLAGS"] + 2  # on/off flag of the equalizer module, 0 during music
PROBE_ADDRESS, PROBE_VALUE = OWN + WORDS - 1, 0x123456  # last word of stage 5, which is not in use
WRITE_TIMEOUT = 1.0

# Without the equalizer the music passes at 0 dB. The presets only cut, so nothing gets louder.
PRESETS = {"mild": -4, "medium": -7, "strong": -10}  # dB at 90 Hz
FREQ, Q, DESIGN_RATE = 90, 0.7, 44100
QUIET = "quiet"
QUIET_FACTOR = 0.1  # -20 dB
LOUDER_LIMIT = 0.05  # dB above 0, for rounding only
UNITY = [0x400000, 1]  # gain 0.5 with exponent 1, as in the flat banks of the firmware


def build(address, value, sender):
    if address in POINTERS:
        if value not in (FACTORY, OWN):
            raise Error(f"pointer value {value:06X} is not allowed")
    elif address == FLAG:
        if value not in (0, 1):
            raise Error("the flag can only be 0 or 1")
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
    alpha = math.sin(w) / 2 / Q
    a0, c = 1 + alpha / a, -2 * math.cos(w)
    return [(1 + alpha * a) / a0, c / a0, (1 - alpha * a) / a0, c / a0, (1 - alpha / a) / a0]


def make_bank(preset):
    """One stage, the other stages are not in use."""
    stage = [QUIET_FACTOR, 0, 0, 0, 0] if preset == QUIET else bass_stage(PRESETS[preset])
    return UNITY + [1] + [word(v) for v in stage] + [0] * (WORDS - 8)


def check_bank(bank):
    """Refuse unstable filters and anything above 0 dB, which is the level without the equalizer."""
    gain, stages = decode(bank)
    for *_, a1, a2 in stages:
        if not (abs(a2) < 1 and abs(a1) < 1 + a2):
            raise Error("unstable filter refused")
    for rate in r["RATES"]:
        for i in range(400):
            f = 5 * (rate / 2 / 5) ** (i / 399)
            if level(gain, stages, f, rate) > LOUDER_LIMIT:
                raise Error(f"filter refused: louder than without the equalizer at {f:.0f} Hz")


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
    """Only continue from the untouched factory state: equalizer off, bank 4 selected and unchanged."""
    if check_state(link) != [FACTORY, FACTORY] or read(link, FLAG):
        raise Error("not the factory state (equalizer off, bank 4 on both channels). Run restore first")
    factory = read_bank(link, FACTORY)
    if hashlib.sha256(b"".join(v.to_bytes(3, "big") for v in factory)).hexdigest() != FACTORY_SHA256:
        raise Error("bank 4 differs from the known factory values")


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
    prepare(link)
    bank = make_bank(preset)
    check_bank(bank)
    for i, value in enumerate(bank):
        write(link, OWN + i, value)
    if read_bank(link, OWN) != bank:
        raise Error("bank 7 is not complete")
    print(f"Bank 7 filled with '{preset}' and verified")
    print("      Hz " + "".join(f"{f:>7}" for f in r["CURVE"]))
    print(preset.ljust(9) + "".join(f"{level(*decode(bank), f, DESIGN_RATE):7.1f}" for f in r["CURVE"]))
    sys.stdout.flush()


def restore(link):
    """Equalizer off, then both channels back to bank 4.

    Only in music mode and only where bank 7 is selected: in other modes, for example during a call,
    the firmware has set flag and banks itself.
    """
    failed = []
    for address in (FLAG, *POINTERS):
        for _ in range(3):
            try:
                if address == FLAG:
                    if read(link, r["MODE"]) == MUSIC_MODE and read(link, FLAG):
                        write(link, FLAG, 0)
                elif read(link, address) == OWN:
                    write(link, address, FACTORY)
                break
            except (Error, OSError) as e:
                error = e
        else:
            failed.append(str(error))
    if failed:
        raise Error("could not switch back: " + "; ".join(failed)
                    + ". Stop the music and switch the headphones off")


def status(link):
    state = [*check_state(link), read(link, FLAG)]
    if state == [OWN, OWN, 1]:
        bank = read_bank(link, OWN)
        name = next((p for p in (*PRESETS, QUIET) if make_bank(p) == bank), "unknown values")
        print(f"The own equalizer is on ({name})")
    elif state == [FACTORY, FACTORY, 0]:
        print("The equalizer is off (factory state)")
    else:
        print("Mixed state: " + " ".join(f"{v:06X}" for v in state) + '. Run "off"')
    return state


def listen(link, preset, seconds=None):
    """Switch the equalizer on with a preset. Without seconds it stays on."""
    if [*check_state(link), read(link, FLAG)] == [OWN, OWN, 1]:
        restore(link)  # bank 7 is only rewritten while it is not in use
    load(link, preset)
    try:
        check_mode(link)
        for pointer in POINTERS:
            write(link, pointer, OWN)
        write(link, FLAG, 1)
        if seconds is None:
            print(f"The equalizer is on with '{preset}' and stays on")
            return
        print(f"The equalizer is on with bank 7 for {seconds} s, Ctrl+C ends it early", flush=True)
        time.sleep(seconds)
        check_mode(link)
        if [read(link, p) for p in POINTERS] == [OWN, OWN] and read(link, FLAG) == 1:
            print("Equalizer and bank 7 were still on at the end")
        else:
            print("The headphones changed the equalizer settings in the meantime")
    except BaseException:
        undo(link)
        raise
    undo(link)
    print("The equalizer is off again, bank 4 is selected")


def undo(link):
    """restore() that signals cannot interrupt."""
    handlers = [(s, signal.signal(s, signal.SIG_IGN)) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]
    try:
        restore(link)
    finally:
        for s, handler in handlers:
            signal.signal(s, handler)


def interrupt(signum, frame):
    raise KeyboardInterrupt


def seconds(text):
    value = int(text)
    if not 5 <= value <= 120:
        raise argparse.ArgumentTypeError("5 to 120")
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("on", "off", "status", "listen", "load", "probe", "restore"))
    ap.add_argument("preset", nargs="?", choices=(*PRESETS, QUIET))
    ap.add_argument("--send", action="store_true", help="really write to the headphones")
    ap.add_argument("--seconds", type=seconds, default=30, help="listening time, 5 to 120 (default 30)")
    way = ap.add_mutually_exclusive_group()
    way.add_argument("--usb", dest="way", action="store_const", const="usb", help="use USB only")
    way.add_argument("--bt", dest="way", action="store_const", const="bt", help="use Bluetooth only")
    args = ap.parse_args()
    if (args.action in ("on", "load", "listen")) != bool(args.preset):
        ap.error("on, load and listen need a preset, the other actions take none")
    if args.action == "restore":
        args.action = "off"
    if not args.send and args.action == "status":
        print("Nothing sent. status only reads, add --send")
        return
    if not args.send:
        print("Nothing sent. Planned writes with 0C/02, each one read back:")
        if args.action == "probe":
            print(f"  {PROBE_ADDRESS:06X}  {PROBE_VALUE:06X}, then the old value again")
        if args.preset:
            print(f"  {OWN:06X}-{OWN + WORDS - 1:06X}  bank 7: "
                  + ("20 dB lower everywhere" if args.preset == QUIET
                     else f"{PRESETS[args.preset]} dB at {FREQ} Hz, 0 dB elsewhere"))
        if args.action in ("on", "listen"):
            print("".join(f"  {p:06X}  {OWN:06X} (bank 7)\n" for p in POINTERS)
                  + f"  {FLAG:06X}  000001 (equalizer on)" + (f"\n  after {args.seconds} s:" * (args.action == "listen")))
        if args.action in ("listen", "off"):
            print(f"  {FLAG:06X}  000000 (equalizer off)")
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
        elif args.action == "status":
            status(link)
        elif args.action in ("on", "listen"):
            listen(link, args.preset, args.seconds if args.action == "listen" else None)
        else:
            check_state(link)
            restore(link)
            print("The equalizer is off, bank 4 is selected")
    except KeyboardInterrupt:
        sys.exit("Interrupted.")
    except (Error, OSError) as e:
        sys.exit(f"Error: {e}")
    finally:
        if link:
            link.close()


if __name__ == "__main__":
    main()
