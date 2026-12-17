"""Simulated headphones, nothing is sent. Run: python3 -m unittest discover nautilus"""
import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

d = runpy.run_path(str(Path(__file__).with_name("dsp_eq_read.py")))
m, u16 = d["m"], d["u16"]
BANK4 = d["BANKS"] + 4 * 28


class Device:
    label, sender = "Simulation", 4
    firmware = bytes.fromhex("010000000e00")
    tail = u16(2)
    silent = False

    def __init__(self):
        self.memory = {a: 0 for a in d["ALLOWED"]}
        self.memory |= {d["VERSION"]: 0x503031, d["IMAGE"]: 1, d["MODE"]: 5, 0x68A2: BANK4, 0xFF98A2: BANK4,
                        BANK4: 0x400000, BANK4 + 1: 1, BANK4 + 2: 1, BANK4 + 3: 0x200000}  # flat, -6 dB
        self.reads, self.commands = [], set()

    def send(self, raw):
        _, cmd, payload = m["parse"](raw)
        self.commands.add(cmd)
        if cmd == m["PRODUCT"]:
            data = m["NAME"].encode("utf-16le")
        elif cmd == m["FIRMWARE"]:
            data = self.firmware
        else:
            assert cmd == (12, 1) and len(payload) == 4
            high, low = m["words"](payload)
            self.reads.append(high << 16 | low)
            value = self.memory[self.reads[-1]]
            data = u16(value >> 16) + u16(value & 0xFFFF) + self.tail
        body = raw[12:16] + data
        self.reply = raw[:8] + u16(len(body)) + u16(m["crc8"](body)) + body

    def receive(self, timeout):
        return [] if self.silent and self.reads else [self.reply]


class TestRead(unittest.TestCase):
    def setUp(self):
        self.dev = Device()

    def invoke(self):
        clock = iter(range(100000))
        with (patch("time.sleep"), patch("time.monotonic", side_effect=lambda: next(clock) * 0.1),
              redirect_stdout(io.StringIO()) as out):
            d["run"](self.dev)
        return out.getvalue()

    def test_music(self):
        out = self.invoke()
        self.assertIn("Confirmed: mode 5 with bank 4", out)
        self.assertIn("-6.0", out)
        self.assertEqual(self.dev.commands, {(1, 2), (1, 3), (12, 1)})
        self.assertEqual(len(self.dev.reads), 5 + 28 + 3)

    def test_other_mode(self):
        self.dev.memory[d["MODE"]] = 3
        self.assertIn("Not the expected music state", self.invoke())

    def test_unknown_pointer_is_not_followed(self):
        self.dev.memory[0x68A2] = self.dev.memory[0xFF98A2] = 0x123456
        self.assertIn("unknown bank pointer 123456", self.invoke())
        self.assertEqual(len(self.dev.reads), 8)

    def test_address_check_stops(self):
        self.dev.memory[d["VERSION"]] = 0x313050
        with self.assertRaisesRegex(m["Error"], "address check failed"):
            self.invoke()
        self.assertEqual(len(self.dev.reads), 1)

    def test_wrong_firmware_reads_nothing(self):
        self.dev.firmware = bytes.fromhex("010000000f00")
        with self.assertRaises(m["Error"]):
            self.invoke()
        self.assertEqual(self.dev.reads, [])

    def test_unexpected_reply(self):
        self.dev.tail = b""
        with self.assertRaisesRegex(m["Error"], "unexpected reply"):
            self.invoke()

    def test_no_reply_stops_after_one_read(self):
        self.dev.silent = True
        with self.assertRaisesRegex(m["Error"], "no reply"):
            self.invoke()
        self.assertEqual(len(self.dev.reads), 1)

    def test_other_addresses_refused(self):
        for address in (0, 0x1000, 0xFF9340, BANK4 | 1 << 24):
            with self.assertRaises(m["Error"]):
                d["build"](address, 4)


if __name__ == "__main__":
    unittest.main()
