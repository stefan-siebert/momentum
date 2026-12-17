# MOMENTUM M2 AEBT 1.0.14: static ANC analysis

Addresses refer to Ghidra's code space in vm.le. In the listing (vm.asm, not included) the word addresses are half as large. The [command list](nautilus-ghidra.tsv) maps the names from the DLL to the call sites. This was the first pass. The register functions and the ANC switch are covered in [ANC registers](ANC-Registers.md).

| Ghidra | Function | Finding |
|---|---|---|
| code:0002ccc8 | WriteAncRegisterPair | Send length 2, receive length 0 |
| code:0002cce6 | ReadAncRegisterByte | Send length 1, receive length 1 |
| code:0002cd28 | GetAncRegisterMask | Looks up the register in the upper byte of the first word and takes the mask from the upper byte of the second word |
| code:0002d218 | ReadAncRegister | 17/01 reads through this routine. Some reads are preceded by writes. |
| code:0002d250 | WriteAndVerifyAncRegister | 17/02 masks the value, writes it and compares the masked read-back. It retries on a mismatch. |
| code:0003b746 | DispatchNautilusCommand | Nautilus dispatcher |
| code:00000362 | InvokeVmTrap98 | Shared VM call, number 0x98. The argument pattern suggests I²C. This is unconfirmed. |

The table starts at data address 0xBC49 (file offset 0x4737E in vm.app). It has 19 entries before the end marker 0xFF. This data is not part of the code-only import vm.le.

For certain registers, the read routine first calls the write routine with the pairs 0x20/0x09 and 0x3F/0x00. So 17/01 is not guaranteed to be free of side effects. For 17/02 the outer handler returns 0 after the internal call. That alone does not prove a successful register access.

The names are analytical assignments. Because XAP prefixes are decoded separately, automatically created function boundaries and cross references should be checked against vm.asm.
