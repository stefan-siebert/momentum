# Reads five values known from CapTune; stops if the connection drops. See NOTES.md
# Usage: captune_reads.py <MAC> <RFCOMM channel>
import socket, sys, time, uuid
u16=lambda v: v.to_bytes(2,'little')
def crc8(d):
    c=0xFF
    for b in d:
        c^=b
        for _ in range(8): c=((c<<1)^7)&0xFF if c&0x80 else (c<<1)&0xFF
    return c
def enc(g,c,data=b""):
    p=u16(g)+u16(c)+data
    raw=b"\xeb\xfe"+u16(1)+u16(1)+u16(0)+u16(len(p))+u16(crc8(p))+p
    return raw.replace(b"\x3f",b"\x3f\x3f").replace(b"\x2a",b"\x3f\x2f")+b"\x2a"
def unesc(b):
    o=bytearray(); i=0
    while i<len(b):
        if b[i]==0x3F and i+1<len(b): o.append(0x2A if b[i+1]==0x2F else b[i+1]); i+=2
        else: o.append(b[i]); i+=1
    return bytes(o)
assert enc(1,0x16).hex()=="ebfe0100010000000400ee00010016002a"
assert enc(6,0x32,b"\x01\x00").hex()=="ebfe0100010000000600c9000600320001002a"
assert enc(0xa,0xe,bytes.fromhex("00003f2a")).hex()=="ebfe010001000000080030000a000e0000003f3f3f2f2a"
print("encoder matches test vectors")
s=socket.socket(socket.AF_BLUETOOTH,socket.SOCK_STREAM,socket.BTPROTO_RFCOMM)
s.settimeout(10); s.connect((sys.argv[1],int(sys.argv[2]))); s.settimeout(0.3)
buf=b""
def ask(name,g,c,data=b"",lead=b""):
    global buf
    f=lead+enc(g,c,data); print(f"OUT {name}: {f.hex(' ')}"); s.send(f); t=time.time(); ok=False
    while time.time()-t<2.5 and not ok:
        try: d=s.recv(1024)
        except socket.timeout: continue
        if not d: print("   closed by peer"); sys.exit()
        print("   IN raw:",d.hex(' ')); buf+=d
        while b"\x2a" in buf:
            ch,buf=buf.split(b"\x2a",1); r=unesc(ch)
            if len(r)<16 or r[:2]!=b"\xeb\xfe": continue
            p=r[12:]; w=lambda o,b=r:int.from_bytes(b[o:o+2],'little')
            print(f"   type={w(4):04x} status/unk={w(6):04x} crc_ok={crc8(p)==w(10)} group={w(0,p):02x} cmd={w(2,p):02x} data={p[4:].hex(' ')}")
            if w(0,p)==g and w(2,p)==c: ok=True
    if not ok: print("   no matching reply")
    return ok
import subprocess
def connected():
    return "Connected: yes" in subprocess.run(["bluetoothctl","info",sys.argv[1]],capture_output=True,text=True).stdout
first=True
for name,g,c in [("voice prompt mode",7,5),("prompt language",7,3),("battery level",0x12,1),("charging state",0x12,2),("sound preset",0xA,8)]:
    ok=ask(f"{name} {g:02x}/{c:02x}",g,c,lead=b"\x2a" if first else b""); first=False
    time.sleep(5)
    if not ok or not connected(): print("STOP: no reply or connection lost"); break
    print("   5s later: connected")
s.close()
