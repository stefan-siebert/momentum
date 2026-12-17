# XAP comparison for MOMENTUM 1.0.14

The SamL98 module is not included because its licence is unclear. Get it with `git clone https://github.com/SamL98/xap2 ghidra-mcp/SamXAP2`. The scripts also need your own firmware dump and the Ghidra project from [disasm](../../disasm/README.md). `python3 ghidra-mcp/setup.py` then installs Ghidra 12.2 and the MCP bridge locally on Fedora x86_64.

Start with `bash ghidra-mcp/start-sam.sh` from the project root and open the program vm.le in SamXAP2. The automatic analysis can be skipped for the comparison. Addresses in the new project are word addresses as in vm.asm. The original project uses byte addresses.

The module comes from [SamL98/xap2](https://github.com/SamL98/xap2/tree/master/data/languages). Ghidra 12.2 imported the same file vm.le with xap2:LE:16:default. The function names and 180 call bookmarks were taken from nautilus-ghidra.tsv. The test compares the direct branch targets decoded by Ghidra itself with this table. The names alone do not prove correct decoding.

| Test | Thaelz with local change | SamL98 |
|---|---:|---:|
| Matching call target | 0/180 | 180/180 |
| Expected function name stored | 179/180 | 180/180 |
| C output for selected routines | 8/8 | 7/8 |

The sample consists of Nautilus calls with prefixes. The previous module evaluated the BSR after the prefix words. The Python listing and the comments already take prefixes into account. In the stored old project, 03/01/02 has the default name FUN_code_0002dc88. The old database was left unchanged.

For 17/01 (01e2c5), SamL98 shows two arguments for ReadAncRegister, and for 17/02 (01e2d0) three for WriteAndVerifyAncRegister. This matches the listing. However, ReadAncRegister itself appears as void although its result is used. The back edge at 01695c is missing in the C code. InvokeVmTrap98 fails with a low-level error. Statements about register boundaries, retries and return values should therefore still be checked against the listing.

To repeat the comparison, close both projects and run `bash ghidra-mcp/compare.sh`. Existing projects are only read. The reports are rewritten. The raw decompiler output (`*.c`) stays local because it is derived from the firmware.
