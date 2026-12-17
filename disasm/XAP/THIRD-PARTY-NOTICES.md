# Third-party provenance

This module is an independent SLEIGH implementation. Instruction encodings are
facts about the XAP hardware, cross-checked across the sources below. No source
code from these projects is copied into the SLEIGH spec; the reference decoders
are vendored under `reference/` for provenance and comparison only.

- **radare2 XAP arch plugin** (`libr/arch/p/xap`, "sorbo '07") — LGPL-3.0.
  The authoritative public XAP decoder; base for the opcode encodings.
  Vendored: `reference/radare2_xap_*.{c,h}`.
- **comex/xap** (`xapdis.py`, `xapdisida.py`) — https://github.com/comex/xap.
  More complete opcode-0 group (enter/leave, special-register load/store) and the
  opcode-2/mode-0 conditional-branch correction. Vendored under `reference/`.
- **xap-tools** (sorbo/darkircop lineage; assembler + disassembler) — used as an
  independent oracle in `test/crosscheck_xaptools.py`. Not redistributed here;
  reconstructable from the Software Heritage archive of the original Gitorious repo.
- **CSR bc_def.h register names** (lorf/csrremote) — memory-mapped register names
  referenced by the comex decoder.

XAP2/XAP2+ background and possible primary sources: CSR patents
WO2006120470A2 / EP1891515A2.

## License

SPDX-License-Identifier: LGPL-3.0-only

Full text in `LICENSE` (LGPL-3.0) and `LICENSE.GPL-3.0` (the GPL-3.0 it extends).

