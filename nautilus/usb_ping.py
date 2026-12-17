"""Sends exactly one Nautilus ping (01/01) over USB HID. Format taken from secomparser.dll:
report ID 01 | EB FE | 0001 | 0004 (USB) | 0000 (main device) | length | CRC | group | command ; no 2A, no escaping"""
import glob, os, select, time
RLEN = 107
u16 = lambda v: v.to_bytes(2, "little")
def crc8(d):
    c = 0xFF
    for b in d:
        c ^= b
        for _ in range(8): c = ((c << 1) ^ 7) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c
dev = next(("/dev/" + p.split("/")[4] for p in glob.glob("/sys/class/hidraw/*/device/uevent")
            if "00001395:0000004C" in open(p).read()), None)
if not dev: raise SystemExit("headphones not found on USB")
p = u16(1) + u16(1)
f = b"\x01\xeb\xfe" + u16(1) + u16(4) + u16(0) + u16(len(p)) + u16(crc8(p)) + p
fd = os.open(dev, os.O_RDWR)
while select.select([fd], [], [], 0.2)[0]: print("stale:", os.read(fd, RLEN).hex(" "))
print(dev, "OUT:", f.hex(" ")); print("write:", os.write(fd, f.ljust(RLEN, b"\0")))
t = time.time(); got = False
while time.time() - t < 4:
    if select.select([fd], [], [], 0.3)[0]:
        d = os.read(fd, RLEN); got = True
        print(f"+{time.time()-t:.2f}s IN ({len(d)}B):", d.rstrip(b"\0").hex(" "))
if not got: print("no reply within 4 s")
os.close(fd)
