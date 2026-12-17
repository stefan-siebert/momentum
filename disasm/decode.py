from pathlib import Path
from struct import unpack
from XAP.xap_model import decode_word,sext8
root=Path(__file__).parent
b=(root.parent/'firmware/extracted/vm.app').read_bytes()
magic,h,n,d=unpack('>8sHIH',b[:16])
assert magic==b'BIGvmApp' and len(b)==2*(h+n+d)
w=unpack(f'>{n}H',b[h*2:(h+n)*2])
(root/'vm.le').write_bytes(b''.join(x.to_bytes(2,'little') for x in w))
start=ext=cnt=0
u=False
with (root/'vm.asm').open('w') as f:
    for i,x in enumerate(w):
        if x and x%256==0 and i<n-1:
            ext=ext*256+sext8(x>>8)
            cnt+=1
            continue
        if x==9 and i<n-1:
            u=True
            continue
        m,a=decode_word(x,ext,cnt,u)
        if a.startswith('rel '):
            a=f'0x{(i+ext*256+sext8(x>>8))&0xffffff:06x}'
        raw=' '.join(f'{v:04x}' for v in w[start:i+1])
        print(f'{start:06x}  {raw:19} {m:8} {a}',file=f)
        start=i+1
        ext=cnt=0
        u=False
