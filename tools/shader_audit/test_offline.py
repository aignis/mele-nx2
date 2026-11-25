"""Synthetic format controls; contains no game data. python3 -m unittest discover -s tools/shader_audit"""
import collections
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
import json
import offline
import replay_index


def shader(payload=0, typ=0, h=42):
    code = struct.pack("<IIII", 0xBEEB03FF, 1, payload, 0xBF810000)
    footer = b"OrbShdr" + bytes([1]) + struct.pack("<IIQ", (16 << 8) | (typ << 2), 0, h)
    return code + footer


class FormatTests(unittest.TestCase):
    def test_provenance_and_hash_collision(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / offline.FILES[0]).write_bytes(shader() * 2 + shader(1))
            (root / offline.FILES[1]).write_bytes(shader())
            offline.inventory(SimpleNamespace(out=root / "out", assets=root, captures=[]))
            inv = json.loads((root / "out/inventory.json").read_text())
            self.assertEqual(inv["summary"]["unique"], 2)
            self.assertEqual(inv["summary"]["occurrences"], 4)
            self.assertEqual(inv["summary"]["footer_hash_conflicts"], 1)
            self.assertEqual(len(inv["programs"][0]["sources"]), 3)

    def test_truncated_footer_and_false_signature(self):
        data = shader() + b"OrbShdr" + bytes(2)
        counts = collections.Counter()
        self.assertEqual(len(list(offline.programs(data, 0, len(data), counts))), 1)
        self.assertEqual(counts["truncated_footer"], 1)
        data = bytes(32) + shader()[16:]
        self.assertEqual(list(offline.programs(data, 0, len(data), collections.Counter())), [])

    def test_capture_ranges(self):
        data = b"ME1FRAME" + struct.pack("<IIII", 1, 0, 1, 0)
        data += struct.pack("<QQ", 0x1000, 400) + shader()
        self.assertEqual(list(offline.capture_ranges(data)), [(40, 80, 0x1000)])
        with self.assertRaises(ValueError):
            list(offline.capture_ranges(b"bad"))
        # No code header may reach into another capture range.
        counts = collections.Counter()
        self.assertEqual(list(offline.programs(shader(), 16, 40, counts)), [])

    def test_pm4_reference_and_indirect(self):
        # Adapt framecap_gcn_probe: SET_SH_REG with a PS program, reached via IB.
        with tempfile.TemporaryDirectory() as t:
            mem = bytearray(1024)
            def put(offset, words):
                struct.pack_into("<"+"I"*len(words), mem, offset, *words)
            put(0, [0xc0023f00, 0x1100, 0, 4])
            put(256, [0xc0027600, 8, 0x12, 0])
            mem[512:552] = shader()
            cap = b"ME1FRAME" + struct.pack("<IIII", 1, 1, 1, 0)
            cap += struct.pack("<QQQQ", 0x1000, 16, 0, 0)
            cap += struct.pack("<QQ", 0x1000, len(mem)) + mem
            path = Path(t)/"test.me1cap"
            path.write_bytes(cap)
            result = replay_index.index(path)
            self.assertEqual(result["errors"], [])
            self.assertEqual(len(result["programs"]), 1)
            self.assertEqual(result["programs"][0]["footer_hash"], "000000000000002a")
            self.assertEqual(result["opcodes"], {"3f":1, "76":1})

    def test_unsupported_stage_preserved(self):
        data = shader(typ=7)
        self.assertEqual(next(offline.programs(data, 0, len(data), collections.Counter()))[0], 7)


if __name__ == "__main__":
    unittest.main()
