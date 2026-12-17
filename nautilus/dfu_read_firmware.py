"""Read the firmware over USB DFU (upload only, never writes firmware).

  dfu_read_firmware.py <output prefix> <USB port, e.g. 1-1.3>

WARNING: starts without asking. Sends 01/06 (EnterDfu), DFU_DETACH and a USB reset, then
reads the image twice. The headphones are unusable until the cable is unplugged and
plugged in again. The image contains pairing data: do not share it. See NOTES.md.
"""
import ctypes,fcntl,glob,hashlib,os,re,select,struct,sys,time
if len(sys.argv)!=3 or not re.fullmatch(r'\d+-\d+(\.\d+)*',sys.argv[2]): sys.exit(__doc__)
LIBC=ctypes.CDLL(None,use_errno=True); OUT=sys.argv[1]; T0=time.monotonic()
NAMES=dict(enumerate('appIDLE appDETACH dfuIDLE dfuDNLOAD-SYNC dfuDNBUSY dfuDNLOAD-IDLE dfuMANIFEST-SYNC dfuMANIFEST dfuMANIFEST-WAIT-RESET dfuUPLOAD-IDLE dfuERROR'.split()))
def say(*a): print('%6.2fs'%(time.monotonic()-T0),*a,flush=True)
def rd(p,m='r'):
    try:
        with open(p,m) as f: return f.read()
    except OSError: return None
def devs():
    r=[]
    for p in glob.glob('/sys/bus/usb/devices/'+sys.argv[2]):
        v,i,n,b=[(rd(p+'/'+x) or '').strip() for x in('idVendor','idProduct','devnum','busnum')]
        if v and n and b: r.append((v+':'+i,int(n),'/dev/bus/usb/%03d/%03d'%(int(b),int(n)),rd(p+'/descriptors','rb') or b''))
    return r[0] if r else None
def dfuif(d):
    o=0; cur=None
    while o+1<len(d) and d[o]>=2:
        e=d[o:o+d[o]]
        if e[1]==4 and len(e)>=9: cur=(e[2],e[7]) if (e[5],e[6])==(0xFE,1) else None
        if e[1]==0x21 and cur and len(e) in(7,9): return cur[0],cur[1],e[2],int.from_bytes(e[5:7],'little')
        o+=d[o]
def crc8(d):
    c=0xFF
    for b in d:
        c^=b
        for _ in range(8): c=((c<<1)^7)&255 if c&128 else (c<<1)&255
    return c
class Dev:
    def __init__(s,node,i):
        s.i=i; s.fd=os.open(node,os.O_RDWR); fcntl.ioctl(s.fd,0x8004550F,struct.pack('I',i))
    def ctl(s,rt,req,val,n,to=5000):
        assert (rt,req) in ((0xA1,2),(0xA1,3),(0xA1,5),(0x21,0))  # UPLOAD GETSTATUS GETSTATE DETACH
        b=ctypes.create_string_buffer(max(n,1))
        a=ctypes.create_string_buffer(struct.pack('=BBHHHI4xQ',rt,req,val,s.i,n,to,ctypes.addressof(b)),24)
        r=LIBC.ioctl(s.fd,ctypes.c_ulong(0xC0185500),a)
        if r<0: e=ctypes.get_errno(); raise OSError(e,os.strerror(e))
        return b.raw[:r]
    def status(s):
        r=s.ctl(0xA1,3,0,6); say('GETSTATUS',r.hex(),'status',r[0],'state',NAMES.get(r[4],r[4])); return r[0],r[4]
    def close(s):
        try: os.close(s.fd)
        except OSError: pass
def wait(pred,sec):
    e=time.monotonic()+sec
    while time.monotonic()<e:
        d=devs()
        if d and pred(d):
            while time.monotonic()<e and not os.access(d[2],os.W_OK): time.sleep(.1)
            return d
        time.sleep(.05)
def stop(m): say('STOP:',m); d=devs(); say('device now:',d and d[:3]); sys.exit(2)
# 1
d=devs()
if not d: stop('headset missing')
if d[0]=='1395:004b':
    h=[ '/dev/'+p.split('/')[4] for p in glob.glob('/sys/class/hidraw/*/device/uevent') if '00001395:0000004B' in (rd(p) or '')]
    if len(h)!=1: stop('hidraw %s'%h)
    p=bytes([1,0,6,0]); f=b'\x01\xeb\xfe\x01\0\x04\0\0\0\x04\0'+bytes([crc8(p),0])+p
    fd=os.open(h[0],os.O_RDWR); os.write(fd,f.ljust(107,b'\0')); say('sent 01/06')
    select.select([fd],[],[],.3); os.close(fd)
    d=wait(lambda x:x[0]=='1395:ffff',10)
if not d or d[0]!='1395:ffff': stop('1395:ffff did not appear')
say('intermediate',d[:3],'dfu if/proto/attr/xfer',dfuif(d[3]))
if not os.access(d[2],os.W_OK): stop('no write access')
time.sleep(3)
# 2
q=dfuif(d[3]); x=Dev(d[2],q[0]); st=x.status()
if st==(0,0):
    old=d
    x.ctl(0x21,0,5000,0); say('DFU_DETACH accepted')
    try: x.status()
    except OSError as e: say('status after detach:',e)
    r=LIBC.ioctl(x.fd,ctypes.c_ulong(0x5514),0); say('USB reset ->',r,'' if r>=0 else os.strerror(ctypes.get_errno()))
    x.close(); time.sleep(3)
    d=wait(lambda y:True,15)
    if not d: stop('device did not return after reset')
    say('after reset',d[:3],'same node' if d[1]==old[1] else 'new node'); say('descriptors',d[3].hex())
    q=dfuif(d[3]); say('dfu if/proto/attr/xfer',q)
    if not q: stop('no DFU interface')
    if not os.access(d[2],os.W_OK): stop('no write access')
    x=Dev(d[2],q[0]); st=x.status()
if st!=(0,2): stop('not dfuIDLE')
if not q[2]&2: stop('upload not advertised')
# 3/4
XF=min(q[3] or 64,4096); sums=[]
for k in (1,2):
    h=hashlib.sha256(); n=tot=0; done=False; t=time.monotonic(); name='%s_upload%d.bin'%(OUT,k)
    with open(name,'xb') as f:
        while tot<32<<20 and time.monotonic()-t<280:
            try: b=x.ctl(0xA1,2,n&0xFFFF,XF)
            except OSError as e:
                say('upload error at block',n,e)
                try: x.status()
                except OSError as e2: say('status failed',e2)
                break
            f.write(b); h.update(b); tot+=len(b); n+=1
            if len(b)<XF: done=True; break
            if n%256==0: say(n,'blocks',tot,'bytes')
    say('read',k,'complete' if done else 'INCOMPLETE',n,'blocks',tot,'bytes sha256',h.hexdigest(),name)
    if not done: break
    sums.append(h.hexdigest())
    if x.status()!=(0,2): break
if len(sums)==2: say('reads identical:',sums[0]==sums[1])
x.close(); d=devs(); say('device now',d and d[:3])
