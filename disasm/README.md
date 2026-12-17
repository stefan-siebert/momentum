# Disassembly of MOMENTUM M2 AEBT 1.0.14

The firmware and all files derived from it (`vm.app`, `vm.asm`, `vm.le` and the Ghidra project) are not included. You need your own dump, see the [notes](../nautilus/NOTES.md).

From the project root, with the unpacked firmware in `firmware/extracted`:

```bash
mkdir -p disasm/project
python3 -B disasm/decode.py      # creates vm.le and vm.asm
bash disasm/run.sh               # imports vm.le into a new Ghidra project
bash disasm/run.sh gui           # opens the project, then double-click vm.le
python3 -B disasm/commands.py    # regenerates COMMANDS.md
```

The launcher expects the Ghidra Flatpak. It makes a temporary copy in /tmp (about 830 MB) and adds the XAP module.
Ghidra saves project changes permanently in the `project` directory.
It is best to skip the automatic analysis of vm.le at first.

vm.asm contains the word address, original words, mnemonic and operands.
Ghidra shows byte addresses (word address times two). The comment at the first word contains the combined
instruction. Where prefixes are used, rely on the operands and branch targets in the comment, because Ghidra
decodes the words one by one. For example, word 0x1b calls target 0x2c4 (Ghidra 0x36 and 0x588).
The two op0u at 0x14faf and 0x14fc5 are unexplained.
The linear listing may contain embedded data. The decompiler and register semantics are experimental.

decode.py skips 48 header bytes and converts the following 127326 words to little endian for Ghidra.
The rest and the separate DSP programs are left out.

The module and xap_model.py come from https://github.com/Thaelz/ghidra-xap
(see XAP/LICENSE and XAP/THIRD-PARTY-NOTICES.md). The `reference/` directory mentioned there is only available
upstream. In xap.slaspec, REL was changed to word offsets from the opcode.
