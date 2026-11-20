from pathlib import Path
import os
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
compiler = shutil.which("clang") or (r"C:\Program Files\LLVM\bin\clang.exe" if os.name == "nt" else "clang")
source = root / "tests/lift_trace_stats_stress.c"

with tempfile.TemporaryDirectory(prefix="lift-trace-stress-") as tmp:
    for unsafe in (True, False):
        exe = Path(tmp) / ("unsafe.exe" if unsafe and os.name == "nt" else "safe.exe" if os.name == "nt" else "unsafe" if unsafe else "safe")
        args = [compiler, "-std=c11", "-O2"]
        if os.name != "nt":
            args += ["-pthread"]
        if unsafe:
            args += ["-DTRACE_STRESS_UNSAFE", "-DLIFT_TRACE_RING_UNSAFE_TEST"]
        subprocess.run(args + [str(source), "-o", str(exe)], check=True)
        result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
        if unsafe:
            if result.returncode == 0:
                raise SystemExit("unsafe baseline unexpectedly passed; race was not reproduced")
            print("unsafe baseline: race reproduced")
            print(result.stderr, end="")
        elif result.returncode != 0:
            print(result.stdout, end="")
            print(result.stderr, end="")
            raise SystemExit("fixed trace stats stress failed")
        else:
            print(result.stdout, end="")
