# Lists all SDP records. Usage: sdp_dump.py <MAC>
import socket, struct, sys, uuid
ADDR = sys.argv[1]
s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, socket.BTPROTO_L2CAP)
s.settimeout(10); s.connect((ADDR, 1))
# ServiceSearchAttributeRequest: pattern = UUID16 0x0100 (L2CAP -> all records), attrs 0x0000-0xFFFF
pat = bytes([0x35,3,0x19,0x01,0x00]); attrs = bytes([0x35,5,0x0A,0,0,0xFF,0xFF])
data=b""; cont=b"\x00"; tid=1
while True:
    p = pat + struct.pack(">H",0xFFFF) + attrs + cont
    s.send(struct.pack(">BHH",0x06,tid,len(p))+p); tid+=1
    r = s.recv(4096)
    assert r[0]==0x07, r.hex()
    n = struct.unpack(">H",r[5:7])[0]
    data += r[7:7+n]; cl = r[7+n]; cont = r[7+n:8+n+cl]
    if cl==0: break
def parse(b,i):
    d=b[i]; t=d>>3; sz=d&7; i+=1
    if t==0: return None,i
    if sz<5: L=[1,2,4,8,16][sz]
    else: L=int.from_bytes(b[i:i+[1,2,4][sz-5]],'big'); i+=[1,2,4][sz-5]
    v=b[i:i+L]; i+=L
    if t in(1,2): return int.from_bytes(v,'big'),i
    if t==3: return ("UUID", str(uuid.UUID(bytes=v)) if L==16 else f"0x{int.from_bytes(v,'big'):04x}"),i
    if t in(4,8): return v.decode(errors='replace'),i
    if t==5: return bool(v[0]),i
    if t in(6,7):
        out=[];j=0
        while j<L: x,j=parse(v,j); out.append(x)
        return out,i
    return v.hex(),i
recs,_=parse(data,0)
names={0:"Handle",1:"ClassIDs",4:"Protocols",5:"Browse",6:"Lang",9:"Profiles",0xd:"AddProtocols",0x100:"Name",0x101:"Descr",0x102:"Provider",0x311:"Features"}
for r in recs:
    print("----")
    for k in range(0,len(r),2):
        print(f"  {names.get(r[k],hex(r[k]))}: {r[k+1]}")
