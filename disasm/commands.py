from pathlib import Path
import struct,re,collections
root=Path(__file__).parent
b=(root.parent/'firmware/extracted/vm.app').read_bytes()
data=struct.unpack('>22931H',b[254700:])
asm={int(l[:6],16):l[28:].strip().split() for l in (root/'vm.asm').read_text().splitlines()}
nxt=dict(zip(asm,list(asm)[1:]))
names=collections.defaultdict(list)
for l in (root.parent/'nautilus/commands_secomparser.txt').read_text().splitlines():
    k,name,*_=l.split()
    suffix=re.findall(r"[ht]=0x([a-f0-9]+)",l)
    names[k.upper()+"".join(f"/{int(x,16):02X}" for x in suffix)].append(name)
def walk(pc,ids):
    for _ in range(90):
        if pc==0x1e269:return
        op,*args=asm[pc]
        a=args[0] if args else ''
        if op=='bsr':
            yield ids,pc,int(a,16)
            return
        if op=='ld' and a=='X,@(0x0,X)':
            for i in range(256):
                yield from walk(nxt[pc],ids+[i])
            return
        if op=='cmp':
            assert a.startswith('X,#')
            diff=ids[-1]-int(a[3:],16)
        if op=='ld' and a.startswith('X,@(0xC'):
            offset=int(a[4:10],16)-0x7400
            assert asm[nxt[pc]]==['brxl']
            pc=nxt[nxt[pc]]+data[offset+ids[-1]]
            continue
        if op in ('beq','bne','bcc','bra') and {'beq':diff==0,'bne':diff!=0,'bcc':diff>=0,'bra':True}[op]:
            pc=int(a,16)
        else:pc=nxt[pc]
    raise ValueError(pc)
rows=[]
for g in range(1,24):
    for ids,pc,h in walk(0x1dbb3+data[0x5796+g],[g]):
        key='/'.join(f'{i:02X}' for i in ids)
        result='Code'
        if asm[h][0]=='ld' and asm[h][1].startswith('AL,#') and asm[nxt[h]]==['rts']:
            result='Constant '+asm[h][1][4:]
        rows.append((key,', '.join(names[key]) or '—',f'{pc:06x}',f'{h:06x}',result))
assert len(rows)==180 and all(len(names[k])==1 for k,*_ in rows)
assert len(set(k[:5] for k,*_ in rows))==172
out=['# MOMENTUM M2 AEBT · Firmware 1.0.14','',
'172 Nautilus command pairs with 180 variants in total. All IDs are hexadecimal. Further fields after group and command are subcommands.',
'The branch targets come from vm.app. The names come from [secomparser.dll](../nautilus/commands_secomparser.txt). The effect on the M2 may differ.',
'The addresses are XAP word addresses in vm.asm (not included). Multiply by two for Ghidra. The dispatcher starts at 01dba3 (Ghidra 03b746).',
'"Code" only means that the routine contains more than an immediate constant return. It can still pass on a rejection. Constant 0x5 is probably a rejection. [Tests on the device](../nautilus/NOTES.md) are documented separately.',
'**Be careful** with 01/06 (DFU mode) and with reboot, pairing and memory commands. No commands were sent to create this list.','']
for g in range(1,24):
    out += [f'## Group {g:02X}','','| ID | Name from DLL | Call | Routine | Return / code |','|---|---|---|---|---|']
    for row in rows:
        if row[0].startswith(f'{g:02X}/'):
            out.append('| '+' | '.join(row)+' |')
    out.append('')
out+=['## Bluetooth AT strings','','These text templates are in the data section. They may be outgoing messages. The offsets refer to the original file vm.app.','','| Byte offset | Template |','|---|---|']
for m in re.finditer(r'AT(?:\+[ -~]+|A\b|D>;)',b.decode('utf-16-be',errors='surrogatepass')):
    out.append(f'| 0x{2*m.start():05x} | `{m.group()}` |')
(root/'COMMANDS.md').write_text('\n'.join(out)+'\n')
