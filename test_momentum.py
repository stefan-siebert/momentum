"""Simulated Nautilus transport, no USB or Bluetooth involved."""
import io
import runpy
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

m = runpy.run_path(str(Path(__file__).with_name("momentum")))
u16 = m["u16"]


class Device:
    label, sender = "Simulation", 4
    firmware = bytes.fromhex("010000000e00")
    power = b"\x3f\x00"
    fail = None
    temperature = u16(27)
    info = {(1, 4): "010000002400", (1, 5): "0000010002000300", (18, 1): "090f0500", (18, 2): "0300"}

    def __init__(self):
        self.modes = {0x8e: 0x9f, 0x8c: 0x4a}
        self.evaluation = {142: 0, 140: 0}
        self.writes = []
        self.reads = []

    def send(self, raw):
        _, cmd, payload = m["parse"](raw)
        if cmd == m["PRODUCT"]:
            data = m["NAME"].encode("utf-16le")
        elif cmd == m["FIRMWARE"]:
            data = self.firmware
        elif cmd in self.info:
            data = bytes.fromhex(self.info[cmd])
        elif cmd == (14, 1):
            assert payload == u16(0xff)
            data = self.temperature
        elif cmd == (23, 1):
            chip, reg = m["words"](payload)
            self.reads.append((chip, reg))
            data = {0x21: self.power, 0x14: u16(self.modes[chip]), 0x3d: u16(self.evaluation[chip])}[reg]
        else:
            assert cmd == (23, 2)
            chip, reg, value = m["words"](payload)
            assert reg in (0x14, 0x3d)
            self.writes.append((chip, value))
            registers = self.modes if reg == 0x14 else self.evaluation
            registers[chip] = value
            if len(self.writes) == self.fail:
                raise OSError("connection lost")
            data = b""
        body = raw[12:16] + data
        self.reply = raw[:8] + u16(len(body)) + u16(m["crc8"](body)) + body

    def receive(self, timeout):
        return [self.reply]


class TestAnc(unittest.TestCase):
    def setUp(self):
        self.dev = Device()
        self.original = self.dev.modes.copy()

    def invoke(self, action="test", delay=None):
        clock = 0.0

        def sleep(seconds):
            nonlocal clock
            clock += seconds
            if delay:
                delay(seconds)

        with (patch("time.sleep", side_effect=sleep),
              patch("time.monotonic", side_effect=lambda: clock),
              redirect_stdout(io.StringIO()) as output):
            m["anc"](self.dev, action)
        return output.getvalue()

    def test_status(self):
        self.invoke("status")
        self.assertFalse(self.dev.writes)

    def test_usb_0b(self):
        self.dev.power = u16(0x0b)
        with patch("time.sleep"), redirect_stdout(io.StringIO()) as output:
            m["anc"](self.dev, "status")
        self.assertIn("MICS MICS_CP MIC", output.getvalue())
        self.assertIn("Test blocked", output.getvalue())
        self.assertEqual(self.dev.reads, [(142, 33), (140, 33)] * 3)
        with self.assertRaises(m["Error"]):
            self.invoke()
        self.assertFalse(self.dev.writes)

    def test_roundtrip(self):
        self.invoke()
        self.assertEqual(self.dev.writes, [(142, 0xdf), (140, 0xca), (140, 0x4a), (142, 0x9f)])
        self.assertEqual(self.dev.modes, self.original)

    def test_monitor(self):
        output = self.invoke()
        for chip in self.original:
            self.assertEqual(self.dev.reads.count((chip, 0x3d)), 12)
        self.assertIn("9.06s", output)
        self.assertIn("all samples", output)
        self.assertEqual(output.count("  after 0x"), 2)

    def test_firmware_reset(self):
        def reset(seconds):
            if seconds > 0.5 and len(self.dev.writes) == 2:
                self.dev.modes[142] = 0x9f
                self.dev.evaluation[142] = 0x0b
        output = self.invoke(delay=reset)
        self.assertIn("!! original value", output)
        self.assertIn("monitor on  mic mute L+R", output)
        self.assertIn("!! EVAL changed", output)
        self.assertEqual(self.dev.modes, self.original)
        self.assertEqual(len(self.dev.writes), 4)

    def test_monitor_error(self):
        def invalid(seconds):
            if len(self.dev.writes) == 2:
                self.dev.evaluation[142] = 255
        with self.assertRaisesRegex(m["Error"], "EVAL"):
            self.invoke(delay=invalid)
        self.assertEqual(self.dev.modes, self.original)

    def test_interrupt(self):
        def stop(seconds):
            if seconds > 0.5 and len(self.dev.writes) == 2:
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.invoke(delay=stop)
        self.assertEqual(self.dev.modes, self.original)

    def test_lost_ack(self):
        self.dev.fail = 2
        with self.assertRaises(OSError):
            self.invoke()
        self.assertEqual(self.dev.modes, self.original)

    def test_restore_failure(self):
        self.dev.fail = 3
        with self.assertRaisesRegex(m["Error"], "restore not confirmed"):
            self.invoke()
        self.assertEqual(len(self.dev.writes), 4)

    def test_bad_power(self):
        for raw in (b"", b"\x00\x00", b"\xff\x00", b"\x20\x01"):
            self.dev.power = raw
            with self.assertRaises(m["Error"]):
                self.invoke()
        self.assertFalse(self.dev.writes)

    def test_wrong_version(self):
        self.dev.firmware = b""
        with self.assertRaises(m["Error"]):
            self.invoke()
        self.assertFalse(self.dev.writes)

    def test_unexpected_source(self):
        self.dev.modes[140] = 0xc4
        with self.assertRaises(m["Error"]):
            self.invoke()
        self.assertFalse(self.dev.writes)

    def test_mute(self):
        output = self.invoke("test-mute")
        self.assertEqual(self.dev.writes, [(142, 3), (140, 3), (140, 0), (142, 0)])
        self.assertEqual(self.dev.modes, self.original)
        self.assertEqual(output.count("mic mute L+R"), 20)
        self.assertNotIn("!!", output)
        self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})

    def test_mute_single(self):
        for action, value, label in (("test-mute-r", 1, "R"), ("test-mute-l", 2, "L")):
            with self.subTest(action):
                self.setUp()
                output = self.invoke(action)
                self.assertEqual(self.dev.writes, [(142, value), (140, value), (140, 0), (142, 0)])
                self.assertEqual(self.dev.modes, self.original)
                self.assertEqual(output.count(f"mic mute {label}\n"), 20)
                self.assertNotIn("!!", output)
                self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})

    def test_mute_single_interrupted(self):
        def stop(seconds):
            if seconds > 0.5 and len(self.dev.writes) == 2:
                raise KeyboardInterrupt
        for action in ("test-mute-r", "test-mute-l"):
            with self.subTest(action):
                self.setUp()
                with self.assertRaises(KeyboardInterrupt):
                    self.invoke(action, stop)
                self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})

    def test_mute_nonzero_baseline(self):
        self.dev.evaluation[140] = 8
        with self.assertRaisesRegex(m["Error"], "EVAL 0x00"):
            self.invoke("test-mute")
        self.assertFalse(self.dev.writes)

    def test_mute_interrupted(self):
        def stop(seconds):
            if seconds > 0.5 and len(self.dev.writes) == 2:
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.invoke("test-mute", stop)
        self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})

    def test_mute_lost_ack(self):
        self.dev.fail = 2
        with self.assertRaises(OSError):
            self.invoke("test-mute")
        self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})
        self.assertEqual(self.dev.modes, self.original)

    def set_state(self, state, delay=None):
        with (patch("time.sleep", side_effect=delay), redirect_stdout(io.StringIO()) as output,
              redirect_stderr(io.StringIO())):
            m["anc_set"](self.dev, state)
        return output.getvalue()

    def test_set_states(self):
        for old in ({142: 0, 140: 0}, {142: 2, 140: 2}, {142: 3, 140: 3}, {142: 3, 140: 0}, {142: 1, 140: 2}):
            for state, value in (("on", 0), ("bass", 2), ("off", 3)):
                with self.subTest(old=old, state=state):
                    self.setUp()
                    self.dev.evaluation = old.copy()
                    self.assertIn(f"ANC: {state} ", self.set_state(state))
                    self.assertEqual(self.dev.evaluation, {142: value, 140: value})
                    self.assertEqual(self.dev.writes, [(c, value) for c in old if old[c] != value])
                    self.assertFalse([r for r in self.dev.reads if r[1] == 0x14])
                    self.assertEqual(self.dev.modes, self.original)

    def test_set_rollback(self):
        for fail in (1, 2):
            with self.subTest(fail=fail):
                self.setUp()
                self.dev.evaluation = {142: 2, 140: 0}
                self.dev.fail = fail
                with self.assertRaises(OSError):
                    self.set_state("off")
                self.assertEqual(self.dev.evaluation, {142: 2, 140: 0})

    def test_set_interrupted(self):
        fired = []

        def stop(seconds):
            if self.dev.writes and not fired:
                fired.append(1)
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.set_state("off", stop)
        self.assertEqual(self.dev.evaluation, {142: 0, 140: 0})

    def test_set_rollback_failure(self):
        def broken(seconds):
            if self.dev.writes:
                raise OSError("disconnected")
        with self.assertRaisesRegex(m["Error"], "restore not confirmed"):
            self.set_state("bass", broken)

    def test_set_refused(self):
        self.dev.evaluation[140] = 8
        with self.assertRaisesRegex(m["Error"], "unexpected EVAL"):
            self.set_state("off")
        self.setUp()
        self.dev.power = u16(0x0b)
        with self.assertRaisesRegex(m["Error"], "not ready"):
            self.set_state("off")
        self.setUp()
        self.dev.firmware = b""
        with self.assertRaises(m["Error"]):
            self.set_state("off")
        self.assertFalse(self.dev.writes)

    def test_status_names(self):
        for values, name in (((0, 0), "on"), ((2, 2), "bass"), ((3, 3), "off"),
                             ((0, 3), "inconsistent"), ((1, 1), "unknown (EVAL 0x01)")):
            self.dev.evaluation = dict(zip((142, 140), values))
            self.assertIn(f"ANC: {name}\n", self.invoke("status"))

    def test_info_temperature(self):
        for raw, text in ((u16(27), "27 °C"), (u16(0xfffb), "-5 °C"), (u16(0x8001), "not available"),
                          (b"", "unexpected reply")):
            with self.subTest(text):
                self.dev.temperature = raw
                with redirect_stdout(io.StringIO()) as output:
                    m["info"](self.dev)
                line = next(x for x in output.getvalue().splitlines() if x.startswith("Temperature"))
                self.assertIn(text, line)
                self.assertIn("3.85 V (level 5)", output.getvalue())

    def test_allowlist(self):
        for cmd, data in [((1, 6), b""), ((14, 1), b""), ((14, 1), u16(0)), ((23, 2), b""), ((23, 2), u16(142)+u16(63)+u16(2)),
                          ((23, 2), u16(142)+u16(0x3d)+u16(8)),
                          ((23, 2), u16(142)+u16(0x3d)+u16(4)),
                          ((23, 1), u16(1)+u16(20))]:
            with self.assertRaises(m["Error"]):
                m["build"](cmd, data, 1)
