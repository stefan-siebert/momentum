"""Simulated headphones, nothing is sent. Run: python3 -m unittest discover nautilus"""
import hashlib
import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

d = runpy.run_path(str(Path(__file__).with_name("dsp_eq_write.py")))
g = d["prepare"].__globals__
m, u16, Error = d["m"], d["u16"], d["Error"]
FACTORY, OWN, POINTERS, FLAG = d["FACTORY"], d["OWN"], d["POINTERS"], d["FLAG"]


def peak(gain):
    return [d["word"](v) for v in d["bass_stage"](gain)]


FLAT = [0x400000, 0, 0, 0, 0]
BANK4 = [0x400000, 1, 4] + FLAT * 3 + peak(-4) + FLAT  # stands in for the factory values


class Device:
    label, sender = "Simulation", 4

    def __init__(self):
        self.memory = {a: 0 for a in {*d["r"]["ALLOWED"], FLAG}}
        self.memory |= {d["r"]["VERSION"]: 0x503031, d["r"]["MODE"]: 5, **dict.fromkeys(POINTERS, FACTORY)}
        self.memory |= {FACTORY + i: v for i, v in enumerate(BANK4)}
        self.start = dict(self.memory)
        self.writes, self.replies = [], []
        self.hook = lambda address, value: value  # what really gets stored
        self.answer = True

    def send(self, raw):
        _, cmd, payload = m["parse"](raw)
        w = m["words"](payload)
        if cmd == m["PRODUCT"]:
            data = m["NAME"].encode("utf-16le")
        elif cmd == m["FIRMWARE"]:
            data = bytes.fromhex("010000000e00")
        elif cmd == (12, 1):
            v = self.memory[w[0] << 16 | w[1]]
            data = u16(v >> 16) + u16(v & 0xFFFF) + u16(2)
        else:
            assert cmd == (12, 2) and len(w) == 4
            address, value = w[0] << 16 | w[1], w[2] << 16 | w[3]
            self.writes.append((address, value))
            self.memory[address] = self.hook(address, value)
            if not self.answer:
                return
            data = b""
        body = raw[12:16] + data
        self.replies.append(raw[:8] + u16(len(body)) + u16(m["crc8"](body)) + body)

    def receive(self, timeout):
        out, self.replies = self.replies, []
        return out


class TestWrite(unittest.TestCase):
    def setUp(self):
        self.dev = Device()
        digest = hashlib.sha256(b"".join(v.to_bytes(3, "big") for v in BANK4)).hexdigest()
        p = patch.dict(g, FACTORY_SHA256=digest)
        p.start()
        self.addCleanup(p.stop)

    def invoke(self, name, *args, sleep=None):
        clock = iter(range(1000000))
        with (patch("time.sleep", side_effect=sleep), redirect_stdout(io.StringIO()) as out,
              patch("time.monotonic", side_effect=lambda: next(clock) * 0.1)):
            d[name](self.dev, *args)
        return out.getvalue()

    def pointers(self):
        return [self.dev.memory[p] for p in POINTERS]

    def state(self):
        return [*self.pointers(), self.dev.memory[FLAG]]

    def test_probe_restores(self):
        self.assertIn("writing works (with", self.invoke("probe"))
        self.assertEqual(self.dev.memory, self.dev.start)
        self.assertEqual(self.dev.writes, [(OWN + 27, 0x123456), (OWN + 27, 0)])

    def test_probe_without_reply(self):
        self.dev.answer = False
        self.assertIn("writing works (without", self.invoke("probe"))

    def test_probe_swapped_words(self):
        self.dev.hook = lambda a, v: (v << 16 | v >> 16) & 0xFFFFFF
        with self.assertRaisesRegex(Error, "but read"):
            self.invoke("probe")
        self.assertEqual(self.dev.memory, self.dev.start)

    def test_load_only_touches_bank_7(self):
        for preset in d["PRESETS"]:
            self.invoke("load", preset)
        changed = {a for a, v in self.dev.memory.items() if v != self.dev.start[a]}
        self.assertTrue(changed <= set(range(OWN, OWN + 28)))
        self.assertEqual(self.pointers(), [FACTORY] * 2)

    def test_presets_lower_the_bass(self):
        for preset, drop in (("mild", 4), ("medium", 7), ("strong", 10)):
            bank = d["make_bank"](preset)
            d["check_bank"](bank)
            self.assertAlmostEqual(d["level"](*d["decode"](bank), 90, 44100), -drop, places=1)
            self.assertAlmostEqual(d["level"](*d["decode"](bank), 2000, 44100), 0, delta=0.1)

    def test_quiet_is_20_db_lower_everywhere(self):
        bank = d["make_bank"]("quiet")
        d["check_bank"](bank)
        for f in (20, 90, 1000, 10000):
            self.assertAlmostEqual(d["level"](*d["decode"](bank), f, 44100), -20, places=2)

    def test_louder_and_unstable_refused(self):
        with self.assertRaisesRegex(Error, "louder"):
            d["check_bank"]([0x400000, 1, 1] + peak(1) + [0] * 20)
        with self.assertRaisesRegex(Error, "louder"):
            d["check_bank"]([0x400000, 2, 0] + [0] * 25)
        with self.assertRaisesRegex(Error, "unstable"):
            d["check_bank"]([0x400000, 1, 1] + peak(-4)[:4] + [0x7FFFFF] + [0] * 20)

    def test_listen_switches_back(self):
        seen = []
        out = self.invoke("listen", "mild", 30, sleep=lambda s: seen.append(self.state()) if s == 30 else None)
        self.assertEqual(seen, [[OWN, OWN, 1]])
        self.assertIn("still on at the end", out)
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])
        writes = [a for a, _ in self.dev.writes if a in (FLAG, *POINTERS)]
        self.assertEqual(writes, [*POINTERS, FLAG, FLAG, *POINTERS])  # flag last on, first off

    def test_interrupt_switches_back(self):
        def sleep(s):
            if s == 30:
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.invoke("listen", "mild", 30, sleep=sleep)
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])

    def test_second_channel_fails(self):
        self.dev.hook = lambda a, v: FACTORY if a == POINTERS[1] else v
        with self.assertRaisesRegex(Error, "but read"):
            self.invoke("listen", "mild", 30)
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])
        self.assertNotIn((FLAG, 1), self.dev.writes)

    def test_on_stays_and_off_undoes(self):
        self.assertIn("stays on", self.invoke("listen", "medium"))
        self.assertEqual(self.state(), [OWN, OWN, 1])
        self.assertIn("is on (medium)", self.invoke("status"))
        self.invoke("restore")
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])
        self.assertIn("factory state", self.invoke("status"))

    def test_on_again_changes_the_preset_while_off(self):
        self.invoke("listen", "mild")
        seen = []
        self.dev.hook = lambda a, v: (seen.append(self.dev.memory[FLAG]) if OWN <= a < OWN + 28 else None, v)[1]
        self.invoke("listen", "strong")
        self.assertEqual(set(seen), {0})
        self.assertIn("is on (strong)", self.invoke("status"))

    def test_failed_on_is_undone(self):
        self.dev.hook = lambda a, v: FACTORY if a == POINTERS[1] else v
        with self.assertRaisesRegex(Error, "but read"):
            self.invoke("listen", "mild")
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])

    def test_status_writes_nothing(self):
        self.dev.memory[FLAG] = 1
        self.assertIn("Mixed state", self.invoke("status"))
        self.assertEqual(self.dev.writes, [])

    def test_restore_command(self):
        self.dev.memory.update({POINTERS[0]: OWN, POINTERS[1]: OWN, FLAG: 1})
        self.invoke("restore")
        self.assertEqual(self.state(), [FACTORY, FACTORY, 0])

    def test_call_banks_are_left_alone(self):
        other = [FACTORY - 28, FACTORY - 56]

        def sleep(s):
            if s == 30:
                self.dev.memory.update(zip(POINTERS, other))
                self.dev.memory[d["r"]["MODE"]] = 3
        with self.assertRaisesRegex(Error, "DSP mode is 3"):
            self.invoke("listen", "mild", 30, sleep=sleep)
        self.assertEqual(self.state(), [*other, 1])
        self.assertEqual(self.dev.writes.count((FLAG, 0)), 0)

    def test_failed_restore_is_reported(self):
        self.dev.hook = lambda a, v: 1 if a == FLAG else v
        with self.assertRaisesRegex(Error, "could not switch back"):
            self.invoke("listen", "mild", 30)

    def test_wrong_state_writes_nothing(self):
        for address, value in ((d["r"]["MODE"], 3), (POINTERS[0], OWN), (FACTORY + 5, 1), (d["r"]["VERSION"], 0),
                               (FLAG, 1)):
            self.dev = Device()
            self.dev.memory[address] = value
            with self.assertRaises(Error):
                self.invoke("listen", "mild", 30)
            self.assertEqual(self.dev.writes, [])

    def test_address_limits(self):
        for address, value in ((OWN - 1, 0), (OWN + 28, 0), (FACTORY, 0), (POINTERS[0], 0), (OWN, 1 << 24),
                               (d["r"]["MODE"], 5), (FLAG, 2), (FLAG + 1, 1), (FLAG - 1, 0)):
            with self.assertRaises(Error):
                d["build"](address, value, 4)


if __name__ == "__main__":
    unittest.main()
