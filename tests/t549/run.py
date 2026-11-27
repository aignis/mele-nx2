#!/usr/bin/env python3
"""Host behavioral mocks + real libnx Switch object, without NRO/link/FTP."""
from pathlib import Path
import os
import re
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "runtime/switch/source"
TEST = Path(__file__).resolve().parent
DKP = Path(os.environ.get("DEVKITPRO", "/opt/devkitpro"))

def run(*args):
    subprocess.run([str(a) for a in args], check=True)

with tempfile.TemporaryDirectory(prefix="t549-") as tmp:
    out = Path(tmp)
    run("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2", "-g",
        "-fsanitize=undefined", "-I"+str(TEST), "-I"+str(SRC), SRC/"lift_rumble.c",
        SRC/"lift_rumble_hid.c", TEST/"test_rumble.c", "-pthread", "-lm", "-o", out/"test")
    run(out/"test")
    cpp = out/"abi.cpp"
    cpp.write_text('#include "lift_rumble.h"\n#include <cstddef>\nstatic_assert(sizeof(LiftRumbleParams)==2);\nstatic_assert(offsetof(LiftRumbleParams,large_motor)==1);\nvoid test(){lift_rumble_set({1,2});lift_rumble_stop();}\n')
    run("c++", "-std=c++17", "-Werror", "-I"+str(SRC), "-c", cpp,"-o",out/"abi.o")
    cpu_mk = (DKP/"libounce/switch2_cpu.mk").read_text()
    cpu_flags = shlex.split(re.search(r"^SWITCH2_CPU\s*:=\s*(.+)$", cpu_mk, re.M)[1])
    cc = DKP/"devkitA64/bin/aarch64-none-elf-gcc"
    for unit in ["lift_rumble", "lift_rumble_hid"]:
        run(cc, "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-O2", "-ffunction-sections",
            *cpu_flags, "-mtp=soft", "-fPIE", "-D__SWITCH__", "-I"+str(DKP/"libnx/include"),
            "-MD", "-MF", out/(unit+".d"), "-c", SRC/(unit+".c"), "-o",out/(unit+".o"))
    core_symbols = subprocess.check_output([str(DKP/"devkitA64/bin/aarch64-none-elf-nm"),"-u",str(out/"lift_rumble.o")], text=True)
    assert "__atomic" not in core_symbols and "hid" not in core_symbols, core_symbols
    obj = out/"lift_rumble_hid.o"
    symbols = subprocess.check_output([str(DKP/"devkitA64/bin/aarch64-none-elf-nm"),"-u",str(obj)], text=True)
    assert "__atomic" not in symbols, symbols
    for symbol in ["hidInitializeVibrationDevices", "hidGetVibrationDeviceInfo", "hidIsVibrationDeviceMounted",
                   "hidSendVibrationValue", "hidSendVibrationGcErmCommand"]:
        assert symbol in symbols, symbols
    print("T549 PASS: C++ ABI header; Switch/libnx object with inline lock-free atomics and all 5 HID imports")
