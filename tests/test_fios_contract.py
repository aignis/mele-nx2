#!/usr/bin/env python3
from pathlib import Path
import shutil
import subprocess
import os
import tempfile

root = Path(__file__).resolve().parents[1]
compiler = shutil.which("clang") or shutil.which("clang-19") or (r"C:\Program Files\LLVM\bin\clang.exe" if os.name == "nt" else "clang")
with tempfile.TemporaryDirectory(prefix="fios-contract-") as d:
    exe = Path(d) / "fios_contract"
    subprocess.run([
        compiler, "-std=c11", "-O2", *([] if os.name == "nt" else ["-pthread", "-D_POSIX_C_SOURCE=200809L"]), "-DME1_FIOS_TEST",
        str(root / "tests/hle/fios_contract.c"),
        str(root / "runtime/bare/libc_shims.c"), "-o", str(exe),
    ], check=True)
    subprocess.run([str(exe)], check=True)
