"""Synthetic fixtures only. Set PYTHONPATH to a folder with the official RP2 assembler for the optional opcode check."""

import sys, types, unittest, binascii, contextlib, io, importlib.util
from unittest.mock import patch
import record_270101_1622 as host

ns = types.SimpleNamespace
pio = ns(SHIFT_LEFT=0, OUT_LOW=2, JOIN_NONE=0)
asm = importlib.util.find_spec("rp2") is not None
mock = {
    "_rp2": ns(PIO=pio),
    "micropython": ns(const=lambda x: x),
    "machine": ns(Pin=object, mem32={}),
}
if not asm:
    mock["rp2"] = ns(PIO=pio, asm_pio=lambda **kw: lambda f: f)
with patch.dict(sys.modules, mock):
    import passive_270101_1621 as fw


def synthetic(mode="merge", flags=0, period=12500):
    masks = [0] * 20000
    if mode != "empty":
        masks[8000:8022] = [1] * 22
        for i in range(8000, 8006):
            masks[i] |= 2
    if mode == "merge":
        masks[8053:8063] = [2] * 10
    if mode == "stuck":
        masks[-1] = 1
    words = [
        sum(masks[j + i] << (14 - 2 * i) for i in range(8)) for j in range(0, 20000, 8)
    ]
    clock = list(range(50, 10000000, period))
    adc = [
        (-253 + i % 5 + (1500 if mode != "empty" and t > 4000000 else 0)) % 2**24
        for i, t in enumerate(clock)
    ]
    if mode == "clip":
        adc[28] = 8388608
    if mode == "frozen":
        adc = [0] * len(clock)
    if mode == "gap":
        clock.pop(22)
        adc.pop(22)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        print("READY")
        fw.dump(
            words,
            [3520 + i * 4000 for i in range(2500)],
            adc,
            clock,
            len(clock),
            flags,
            9999530,
        )
    return out.getvalue().encode()


class Checks(unittest.TestCase):
    @unittest.skipUnless(asm, "Official rp2.py optional")
    def test_assembly(self):
        self.assertEqual(list(fw.beam_pair[0]), [0x4002, 0xE02E, 0x1F42, 0xB142])
        self.assertEqual(
            list(fw.scale_reader[0]),
            [
                0x2020,
                0xE037,
                0xE001,
                0x4001,
                0xE000,
                0x42,
                0xE101,
                0xE000,
                0x8020,
                0x20A0,
            ],
        )

    def test_crc_fallback(self):
        with patch.object(fw, "binascii", ns()):
            self.assertEqual(
                fw.checksum(b"abc", fw.checksum(b"123", 0)), binascii.crc32(b"123abc")
            )

    def test_optics(self):
        state = [0, 0]
        tx = [lambda v: state.__setitem__(0, v), lambda v: state.__setitem__(1, v)]
        rx = [lambda: 1 - state[0], lambda: 1 - state[1]]
        with patch.object(fw, "time", ns(sleep_ms=lambda _: None)):
            fw.check_optics(rx, tx)
            for bad in ([lambda: 1, rx[1]], [lambda: 0, rx[1]], rx[::-1]):
                self.assertRaises(RuntimeError, fw.check_optics, bad, tx)

    def test_merge(self):
        report, m, w = host.analyze(synthetic().replace(b"\n", b"\r\n"), 2)
        self.assertEqual(
            (len(m), len(w), w[0][1], report["delta_counts"]), (20000, 800, -253, 1500)
        )
        self.assertEqual(report["pulses_ms_start_width"]["A"], [[4000, 11]])
        self.assertEqual(report["pulses_ms_start_width"]["B"], [[4000, 3], [4026.5, 5]])
        self.assertEqual(report["warnings"], ["A pulse count differs from known input"])

    def test_control(self):
        for mode, n in [("empty", 0), ("one", 1)]:
            for period in (12500, 100000):
                self.assertEqual(
                    host.analyze(synthetic(mode, period=period), n)[0]["warnings"], []
                )

    def test_corrupt(self):
        raw = synthetic()
        for bad in [
            raw[:-15],
            raw.replace(b"3520", b"3521", 1),
            synthetic(flags=1),
            synthetic(flags=2),
            synthetic("clip"),
        ]:
            self.assertRaises(ValueError, host.decode, bad)
        self.assertRaisesRegex(
            ValueError, "remained dark", host.analyze, synthetic("stuck"), 1
        )

    def test_sequence(self):
        lines = synthetic().splitlines()
        lines[2], lines[3] = lines[3], lines[2]
        lines[-1] = b"CRC,%08x" % binascii.crc32(b"\n".join(lines[1:-1]) + b"\n")
        with self.assertRaisesRegex(ValueError, "sequence"):
            host.decode(b"\n".join(lines))

    def test_warning(self):
        for mode, issue in [
            ("gap", "Irregular scale timing"),
            ("frozen", "Frozen scale signal"),
        ]:
            self.assertIn(issue, host.analyze(synthetic(mode), 1)[0]["warnings"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--example"]:
        sys.stdout.buffer.write(synthetic())
    else:
        unittest.main()
