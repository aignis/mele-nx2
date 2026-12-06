#!/usr/bin/env python3
"""Host regression runner for renderer/base133/layers/09/video_core/amdgpu/pm4_cmds.h."""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "renderer/switch_videocore/tests/pm4_cmds_guestcast_regression.cpp"
T8_HDR = ROOT / "renderer/base133/layers/02/t8_guest_memory.h"

INCLUDES = [
    ROOT / "renderer/base133/layers/01",
    ROOT / "renderer/base133/layers/02",
    ROOT / "renderer/base133/layers/09",
    ROOT / "renderer/base133/base",
    ROOT / "renderer/base133/fallback-f952",
    ROOT / "third_party/noncorpus/spdlog/include",
    ROOT / "third_party/noncorpus/fmt/include",
]


def main() -> None:
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        raise RuntimeError("C++ host compiler (g++/clang++) not found in PATH")

    with tempfile.TemporaryDirectory(prefix="pm4-guestcast-") as tmp:
        exe = Path(tmp) / "pm4_cmds_guestcast_regression"
        cmd = [
            compiler,
            "-std=gnu++23",
            "-O2",
            "-DNDEBUG",
            "-D__SWITCH__",
            "-DFMT_HEADER_ONLY",
            "-DSPDLOG_HEADER_ONLY",
            *[f"-I{inc}" for inc in INCLUDES],
            "-include",
            str(T8_HDR),
            str(SRC),
            "-o",
            str(exe),
        ]
        subprocess.run(cmd, check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    main()
