#!/usr/bin/env python3
"""Tests for scripts/analyze_sd_logs.py.

Run:
    python tests/test_analyze_sd_logs.py
    python -m unittest tests.test_analyze_sd_logs

Covers PASS, FAIL (falta X), NO EJECUTADO, the dynamic probe case with
TIMEOUT, the io.log IO_HASH comparison against --file, and the guard that
fails when PROGRESS.md mentions a mark the analyzer does not know.
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_sd_logs as ana


def run_main(argv):
    """Call ana.main() with stdout/stderr swallowed to keep test output clean."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        return ana.main(argv)


def write(directory: Path, name: str, content: str) -> None:
    (directory / name).write_text(content, encoding="utf-8")


# --- synthetic log bodies ----------------------------------------------------
PASS_PROBE = (
    "[run 1] version=1.0 fecha=...\n"
    "[entorno]\nprocesador=...\nbloque=entorno estado=OK ms=3\n\n"
    "[memoria]\ntotal=...\nbloque=memoria estado=OK ms=50\n\n"
    "[fin run 1]\n"
)
PASS_LIFT = "TABLE_SRC 75320 81e271d0\nTABLE_OK 75320\nBLOCK_OK b3ded0 0\n"
PASS_PRESENT = "PRESENT_OK frame=60\n"
PASS_VKDIAG = "VK_INSTANCE_OK\nVK_DEVICE_OK\nVK_SWAPCHAIN_OK\nVK_FRAME_OK\nVK_DONE\n"
PASS_PAD = "PAD_INIT_OK style=0x1 active=0x1\nPAD_STICKS lx=0 ly=0 rx=0 ry=0\nPAD_DONE\n"
PASS_RUNTIME = (
    "RUNTIME_FS_OK\nRUNTIME_NATIVE_OK\nRUNTIME_NATIVE_DONE\n"
    "RUNTIME_READY\nRUNTIME_FRAME_OK\nRUNTIME_DONE\n"
)
PASS_IO = (
    "IO_SD_OK\nIO_PATH me1/BioGame/CookedOrbis/Coalesced_INT.bin\n"
    "IO_OPEN_OK me1/BioGame/CookedOrbis/Coalesced_INT.bin\n"
    "IO_STAT 555580\nIO_READ_OK 65536\nIO_HASH 0123456789abcdef\nIO_DONE\n"
)


class FnvTests(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(ana.fnv1a64(b""), 0xCBF29CE484222325)
        self.assertEqual(ana.fnv1a64(b"a"), 0xAF63DC4C8601EC8C)


class ProgressCoverageTests(unittest.TestCase):
    def test_no_unknown_marks_in_protocol(self):
        """PROGRESS.md is the source of truth: every mark it mentions for the
        seven SD-log tests must be known to the analyzer (else the analyzer has
        gone stale and must be updated)."""
        unknown = ana.unknown_protocol_marks(ana.DEFAULT_PROGRESS)
        self.assertEqual(
            unknown, [],
            "PROGRESS.md menciona marcas que analyze_sd_logs no conoce: %r" % unknown)


class AnalyzeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _fill_all_passing(self):
        write(self.dir, "probe.txt", PASS_PROBE)
        write(self.dir, "lift.log", PASS_LIFT)
        write(self.dir, "present.log", PASS_PRESENT)
        write(self.dir, "vkdiag.log", PASS_VKDIAG)
        write(self.dir, "pad.log", PASS_PAD)
        write(self.dir, "runtime.log", PASS_RUNTIME)
        write(self.dir, "io.log", PASS_IO)

    def test_all_pass(self):
        self._fill_all_passing()
        results = ana.analyze_dir(self.dir, None)
        self.assertTrue(all(r.status == "PASS" for r in results), results)
        self.assertEqual(run_main(["--dir", str(self.dir)]), 0)

    def test_fail_missing_mark(self):
        self._fill_all_passing()
        write(self.dir, "lift.log", "TABLE_SRC 75320 81e271d0\nTABLE_OK 75320\n")
        results = ana.analyze_dir(self.dir, None)
        lift = next(r for r in results if r.name == "lift.log")
        self.assertEqual(lift.status, "FAIL")
        self.assertEqual(lift.reason, "falta BLOCK_OK")
        self.assertEqual(run_main(["--dir", str(self.dir)]), 1)

    def test_no_ejecutado(self):
        # Only two logs copied back: the rest are "no ejecutado", never a fail.
        write(self.dir, "vkdiag.log", PASS_VKDIAG)
        write(self.dir, "pad.log", PASS_PAD)
        results = ana.analyze_dir(self.dir, None)
        by_name = {r.name: r for r in results}
        self.assertEqual(by_name["vkdiag.log"].status, "PASS")
        self.assertEqual(by_name["pad.log"].status, "PASS")
        for name in ("probe.txt", "lift.log", "present.log", "runtime.log", "io.log"):
            self.assertEqual(by_name[name].status, "NO EJECUTADO", name)
        # Absent tests are informational: exit code stays 0.
        self.assertEqual(run_main(["--dir", str(self.dir)]), 0)

    def test_probe_timeout(self):
        write(self.dir, "probe.txt",
              "[run 1] version=1.0\n"
              "[entorno]\nbloque=entorno estado=OK ms=3\n\n"
              "[memoria]\nbloque=memoria estado=TIMEOUT ms=20000 detalle=watchdog 20 s\n"
              "SEC02_TIMEOUT\n")
        res = ana.analyze_probe((self.dir / "probe.txt").read_text())
        self.assertEqual(res.status, "FAIL")
        self.assertIn("TIMEOUT", res.reason)

    def test_probe_pass_with_dynamic_sec_marks(self):
        # Protocol model: dynamic SECnn_* marks, names not required.
        write(self.dir, "probe.txt",
              "SEC01_BEGIN\nSEC01_OK\nSEC02_BEGIN\nSEC02_OK\n")
        res = ana.analyze_probe((self.dir / "probe.txt").read_text())
        self.assertEqual(res.status, "PASS")

    def test_io_hash_match_and_mismatch(self):
        blob = bytes(range(256)) * 256          # exactly 64 KiB
        asset = self.dir / "asset.bin"
        asset.write_bytes(blob)
        good = ana.fnv1a64(blob)

        io_body = (
            "IO_SD_OK\nIO_PATH asset.bin\nIO_OPEN_OK asset.bin\n"
            "IO_STAT 65536\nIO_READ_OK 65536\nIO_HASH %016x\nIO_DONE\n" % good)
        write(self.dir, "io.log", io_body)
        results = ana.analyze_dir(self.dir, asset)
        io = next(r for r in results if r.name == "io.log")
        self.assertEqual(io.status, "PASS")
        self.assertIn("hash OK", io.reason)

        write(self.dir, "io.log", io_body.replace("%016x" % good, "0000000000000000"))
        results = ana.analyze_dir(self.dir, asset)
        io = next(r for r in results if r.name == "io.log")
        self.assertEqual(io.status, "FAIL")
        self.assertIn("hash mismatch", io.reason)

    def test_missing_dir(self):
        self.assertEqual(run_main(["--dir", str(self.dir / "nope")]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
