"""Simulated headphones, nothing is sent. Run: python3 -m unittest discover nautilus"""
import io
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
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

    def invoke(self, *args):
        clock = iter(range(100000))
        with (patch("time.sleep"), patch("time.monotonic", side_effect=lambda: next(clock) * 0.1),
              redirect_stdout(io.StringIO()) as out):
            d["run"](self.dev, *args)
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

    def test_activity(self):
        self.assertIn("Channel A: filter memory is empty", self.invoke(d["activity"]))
        self.dev.memory[0x4185] = 7
        self.assertIn("Channel A: filter memory is not empty but stands still", self.invoke(d["activity"]))

        class Running(dict):
            def __getitem__(self, a):
                if a == 0x41A3:
                    self[a] = self.get(a) + 1
                return self.get(a)
        self.dev.memory = Running(self.dev.memory)
        self.assertIn("Channel B: filter memory changes", self.invoke(d["activity"]))
        self.assertEqual(self.dev.commands, {(1, 2), (1, 3), (12, 1)})

    def test_scan_only_reads(self):
        with redirect_stderr(io.StringIO()):
            out = self.invoke(d["scan"])
        self.assertIn("0068A2 FF93B1 FF93B1\n", out)
        self.assertEqual(self.dev.commands, {(1, 2), (1, 3), (12, 1)})
        self.assertFalse([a for a in self.dev.reads if a & 0xFFFF >= 0xFE00])  # no hardware registers

    def test_modules(self):
        self.assertIn("Modules on: none", self.invoke(d["modules"]))
        self.dev.memory[0x6161] = 1
        out = self.invoke(d["modules"])
        self.assertIn("Modules on: 02", out)
        self.assertRegex(out, "equalizer +on")

    def test_other_addresses_refused(self):
        for address in (0, 0x1000, 0xFF9340, BANK4 | 1 << 24):
            with self.assertRaises(m["Error"]):
                d["build"](address, 4)


if __name__ == "__main__":
    unittest.main()
