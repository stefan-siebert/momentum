#!/usr/bin/env python3
"""Unpack the file system of a CSR-dfu2 image (read only, no device needed).

  fw_unpack.py <image.bin> <new target directory>

For the layout see NOTES.md. Files are written with the bytes of each 16-bit word
swapped (big endian), so that text and SBC are directly readable.
"""
import hashlib
import os
import re
import struct
import sys


def main():
    d = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    if d[:8] != b"CSR-dfu2":
        sys.exit("not a CSR-dfu2 image")
    base = d.index(b"iFel")
    word = lambda o: struct.unpack_from("<H", d, base + 2 * o)[0]
    long = lambda o: word(o) << 16 | word(o + 1)
    size, count = long(2), word(4)
    print(f"file system at {base:#x}, {size} words, {count} entries")
    os.makedirs(out)
    used = []

    def name(off):
        n = word(off)
        return "".join(chr(word(off + 1 + i)) for i in range(n))

    def walk(i, path, depth=0):
        flags, a, b = long(5 + 6 * (i - 1)), long(7 + 6 * (i - 1)), long(9 + 6 * (i - 1))
        nm = name(flags & 0xFFFFFF) if i > 1 else ""
        if i > 1 and (not re.fullmatch(r"[A-Za-z0-9_. -]+", nm) or nm in (".", "..")):
            sys.exit(f"unexpected name {nm!r} in entry {i}")
        if flags >> 31:
            if a <= i or depth > 8:
                sys.exit("broken directory")
            os.makedirs(os.path.join(out, path, nm), exist_ok=True)
            for c in range(a, a + b):
                walk(c, os.path.join(path, nm), depth + 1)
            return
        start = base + 2 * a
        raw = d[start:start + b + (b & 1)]
        if len(raw) < b:
            sys.exit("file runs past the end")
        swapped = bytearray(raw)
        swapped[0::2], swapped[1::2] = raw[1::2], raw[0::2]
        p = os.path.join(path, nm)
        with open(os.path.join(out, p), "xb") as f:
            f.write(swapped[:b])
        used.append((start, start + len(raw)))
        print(f"{p:28} {start:#9x} {b:7} bytes  flags {flags >> 24:02x}  start {bytes(swapped[:12]).hex()}"
              f"  sha256 {hashlib.sha256(swapped[:b]).hexdigest()[:12]}")

    walk(1, "")
    used.sort()
    for (a, b), (c, _) in zip(used, used[1:]):
        if c != b:
            print(f"gap/overlap: {b:#x}..{c:#x} ({c - b} bytes)")
    print(f"last file ends at {used[-1][1]:#x}, image at {len(d):#x}")


main()
