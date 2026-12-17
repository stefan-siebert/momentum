#!/usr/bin/env python3
"""
xap_model.py — executable model of the ghidra-xap SLEIGH decode + prefix fold-in.

This is the *reference twin* of xap.slaspec (opcode table + FoldXapPrefixes.java
fold math). It exists so the opcode->mnemonic mapping and the prefix
reassembly can be regression-tested on any machine, without a Ghidra install.
The authoritative test of the compiled .sla is test/run_headless.sh (CI).

Decode follows the sorbo/radare2 encoding with the comex/xap corrections that
the .slaspec adopts:
  * opcode 2 / mode 0        = bgt/bge/ble/bcz (NOT `print`)
  * opcode 0 operand group   = enter/leave, st/ld <sreg>,@(op,Y), else op0u
Prefix fold: ext=(ext<<8)+sext8(hi) per prefix; full=(ext<<8)+sext8(operand).
"""

REGS = ("AH", "AL", "X", "Y")


def sext8(b):
    b &= 0xff
    return b if b < 0x80 else b - 0x100


def _src(mode, val):
    if mode == 0:
        return "#0x%X" % (val & 0xffffff)
    if mode == 1:
        return "@0x%X" % (val & 0xffffff)
    if mode == 2:
        return "@(0x%X,X)" % (val & 0xffffff)
    return "@(0x%X,Y)" % (val & 0xffffff)


def decode_word(word, ext=0, npfx=0, unsigned=False):
    """Decode a single 16-bit instruction word, given already-accumulated
    prefix ext (folded high bits) and prefix count. Returns (mnem, ops_str)."""
    operand = (word >> 8) & 0xff
    opcode = (word >> 4) & 0xf
    reg = (word >> 2) & 3
    mode = word & 3
    full = (ext << 8) + sext8(operand)
    uval = full & (0xffffff if npfx >= 2 else 0xffff)

    # fixed single-word encodings
    fixed = {0x0000: "nop", 0x0004: "brk", 0x0008: "sleep", 0x000C: "sif",
             0x00E2: "rts", 0x000D: "rti", 0xFE09: "brxl", 0xFF09: "bc",
             0x0009: "u",
             0x0001: "st FLAGS", 0x0002: "st UX", 0x0003: "st UY",
             0x0005: "ld FLAGS", 0x0006: "ld UX", 0x0007: "ld UY",
             0x000A: "st XH", 0x000E: "ld XH"}
    if word in fixed and npfx == 0:
        return (fixed[word], "")

    if opcode == 0:
        # operand-bearing opcode-0 group
        low = word & 0xf
        if reg == 2 and mode == 3:
            return ("enter", "0x%X" % uval)
        if reg == 3 and mode == 3:
            return ("leave", "0x%X" % uval)
        sstore = {0x1: "st flags,", 0x2: "st ux,", 0x3: "st uy,", 0xa: "st xh,"}
        sload = {0x5: "ld flags,", 0x6: "ld ux,", 0x7: "ld uy,", 0xe: "ld xh,"}
        # per slaspec: st/ld sreg use Y-indexed slot @(operand,Y)
        if low in sstore:
            return (sstore[low].rstrip(","), "@(0x%X,Y)" % uval)
        if low in sload:
            return (sload[low].rstrip(","), "@(0x%X,Y)" % uval)
        return ("op0u", "0x%X" % uval)

    if opcode == 1:
        return ("ld", "%s,%s" % (REGS[reg], _src(mode, uval)))
    if opcode == 2:
        if mode == 0:
            return (("bgt", "bge", "ble", "bcz")[reg], "rel 0x%X" % (full & 0xffffff))
        return ("st", "%s,%s" % (REGS[reg], _src(mode, uval)))
    alu = {3: "add", 4: "addc", 5: "sub", 6: "subc", 7: "nadd", 8: "cmp",
           0xB: "or", 0xC: "and", 0xD: "xor"}
    if opcode in alu:
        return (alu[opcode], "%s,%s" % (REGS[reg], _src(mode, uval)))
    if opcode == 9:
        if reg == 0:
            return ("umult" if unsigned else "smult", _src(mode, uval))
        if reg == 1:
            return ("udiv" if unsigned else "sdiv", _src(mode, uval))
        if reg == 2:
            return ("tst", _src(mode, uval))
        # reg == 3
        if mode == 0:
            return ("bsr", "rel 0x%X" % (full & 0xffffff))
        return ("bsr", _src(mode, uval))
    if opcode == 0xA:
        if reg == 0:
            return ("asl", _src(mode, uval))
        if reg == 1:
            return ("lsr" if unsigned else "asr", _src(mode, uval))
        if reg == 2:
            return ("rol", _src(mode, uval))
        return ("ror", _src(mode, uval))
    if opcode == 0xE:
        mn = ("bra", "blt", "bpl", "bmi")[reg]
    elif opcode == 0xF:
        mn = ("bne", "beq", "bcc", "bcs")[reg]
    else:
        return ("?", "0x%04X" % word)
    if mode == 0:
        return (mn, "rel 0x%X" % (full & 0xffffff))
    return (mn, _src(mode, uval))


def decode_stream(words):
    """Decode a list of words, folding prefixes and the u modifier."""
    out = []
    ext = 0
    npfx = 0
    unsigned = False
    for w in words:
        lo = w & 0xff
        if w != 0 and lo == 0:            # prefix
            ext = (ext << 8) + sext8((w >> 8) & 0xff)
            npfx += 1
            continue
        if w == 0x0009:                   # u modifier
            unsigned = True
            continue
        mn, ops = decode_word(w, ext, npfx, unsigned)
        out.append((mn, ops))
        ext = 0
        npfx = 0
        unsigned = False
    return out


if __name__ == "__main__":
    import sys
    words = [int(x, 16) for x in sys.argv[1:]]
    for mn, ops in decode_stream(words):
        print(mn, ops)

