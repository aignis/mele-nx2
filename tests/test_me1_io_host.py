"""Compile and run the host-backend test for the me1_io asset layer.

Runs the C harness (tests/me1_io_host_check.c + runtime/vfs/me1_io_host.c)
against a self-contained fixture and, when the ME1 dump is present, against
the real Coalesced_INT.bin (size + first bytes + offset read + EOF).

Reproducible one-liner (Windows, with LLVM clang installed):
    python tests/test_me1_io_host.py
"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
VFS = REPO / "runtime/vfs"
HARNESS = REPO / "tests" / "me1_io_host_check.c"
COALESCED_REL = "BioGame/CookedOrbis/Coalesced_INT.bin"
COALESCED_SIZE = 555580
COALESCED_LEGAL_OFF = 0x77442


def find_clang() -> str:
    clang = shutil.which("clang")
    if clang:
        return clang
    for candidate in ("C:/Program Files/LLVM/bin/clang.exe", "C:/Program Files/LLVM/bin/clang-cl.exe"):
        if Path(candidate).exists():
            return candidate
    raise RuntimeError("clang not found (expected 'clang' on PATH or C:/Program Files/LLVM/bin/clang.exe)")


def compile_harness(clang: str, work: Path) -> Path:
    exe = work / "me1_io_host_check.exe"
    subprocess.run(
        [clang, "-std=c11", "-D_CRT_SECURE_NO_WARNINGS", "-Wall", "-Wextra", "-Werror",
         "-pedantic", "-I", str(VFS), str(HARNESS), str(VFS / "me1_io_host.c"), "-o", str(exe)],
        check=True,
    )
    return exe


def run_check(exe: Path, root: str, rel: str, size: int, first: bytes, off: int, off_bytes: bytes) -> None:
    result = subprocess.run(
        [str(exe), root, rel, str(size), first.hex(), str(off), off_bytes.hex()],
        capture_output=True, text=True,
    )
    print(f"{rel}: {result.stdout.strip()}")
    if result.returncode:
        sys.stderr.write(result.stderr)
        raise RuntimeError(f"harness failed for {rel}")


def find_game_root() -> Path | None:
    candidates = [
        REPO.parent / "UP0006-CUSA19500_00-METR000000000000-A0100-V0100" / "ME1",
        Path("V:/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1"),
    ]
    for root in candidates:
        if (root / COALESCED_REL).exists():
            return root
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--real-root", type=Path, help="override the game ME1/ root")
    args = ap.parse_args()

    clang = find_clang()
    with tempfile.TemporaryDirectory(prefix="me1-io-host-") as tmp:
        work = Path(tmp)
        exe = compile_harness(clang, work)

        fixture = work / "fixture.bin"
        data = bytes(range(256))
        fixture.write_bytes(data)
        run_check(exe, str(work), "fixture.bin", 256, data[:8], 0x10, data[0x10:0x14])

        real_root = args.real_root or find_game_root()
        if real_root is None:
            print("SKIP real Coalesced_INT.bin (ME1 dump not found; pass --real-root)")
            return 0
        real = real_root / COALESCED_REL
        blob = real.read_bytes()
        run_check(exe, str(real_root), COALESCED_REL, len(blob), blob[:8],
                  COALESCED_LEGAL_OFF, blob[COALESCED_LEGAL_OFF:COALESCED_LEGAL_OFF + 4])
        if len(blob) != COALESCED_SIZE:
            raise RuntimeError(f"unexpected Coalesced_INT.bin size {len(blob)} != {COALESCED_SIZE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
