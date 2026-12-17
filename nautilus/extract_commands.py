# Extracts command names and numbers from an objdump listing of secomparser.dll.
# Usage: extract_commands.py <objdump output>
import re,sys
fn=None; res={}
for l in open(sys.argv[1]):
    m=re.match(r'[0-9a-f]+ <(.+)>:$',l.strip())
    if m: fn=m[1]; regs={}; arg=None; out=[]; size=None; slot={}; continue
    if not fn: continue
    p=l.strip().split('\t'); 
    if len(p)<2: continue
    i=re.sub(r'\s+',' ',p[1]).strip()
    if m:=re.match(r'mov (e[a-ds][xip]|e[bs]p),0x([0-9a-f]+)$',i): regs[m[1]]=int(m[2],16)
    elif m:=re.match(r'xor (\w+),(\w+)$',i): regs[m[1]]=0 if m[1]==m[2] else None
    elif m:=re.match(r'mov DWORD PTR \[esp\+0x([0-9a-f]+)\],(.+)$',i):
        v=m[2]; slot[int(m[1],16)]=int(v,16) if v.startswith('0x') else regs.get(v)
    elif m:=re.match(r'(mov|movzx|movsx|lea|add|sub|and|or) (\w+),',i): regs[m[2]]=None
    elif i.startswith('call'):
        if m:=re.search(r'<__?_?ZlsR14COutByteStream(\w)>',i): out.append((m[1],slot.get(4)))
        elif 'SendCommand' in i and out and fn not in res: res[fn]=(list(out),slot.get(8),slot.get(16))
        for r in('eax','ecx','edx'): regs[r]=None
sz={'h':'u8->u16?','t':'u16','j':'u32','i':'i32','a':'i8','c':'c','s':'i16'}
rows=[]
for f,(o,tx,rx) in res.items():
    c=[v for _,v in o[:2]]; rows.append((c,f.lstrip('_'),o[2:],tx,rx))
for c,f,a,tx,rx in sorted(rows,key=lambda r:(str(r[0][0] if r[0][0] is not None else 999).zfill(4),str(r[0][1] if len(r[0])>1 and r[0][1] is not None else 999).zfill(4))):
    h='/'.join('??' if v is None else f'{v:02x}' for v in c)
    print(f"{h:8} {f:42} args={[ (t if v is None else f'{t}={v:#x}') for t,v in a]} tx={tx} rxbuf={rx}")
