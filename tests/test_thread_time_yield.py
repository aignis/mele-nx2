"""Native regression test for time polling with only the slot-less main guest."""
import pathlib
import shutil
import subprocess
import tempfile


def main() -> int:
    root = pathlib.Path(__file__).resolve().parents[1]
    cc = (shutil.which("clang") or shutil.which("gcc") or
          "C:/Program Files/LLVM/bin/clang.exe")
    if not pathlib.Path(cc).exists() and not shutil.which(cc):
        cc = None
    if not cc:
        print("no native C compiler")
        return 1
    with tempfile.TemporaryDirectory(prefix="thread-time-yield-") as td:
        exe = pathlib.Path(td) / "contract"
        build = subprocess.run([
            cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", str(root / "runtime/switch/source"),
            str(root / "tests/thread_time_yield_contract.c"),
            str(root / "runtime/switch/source/lift_threads.c"),
            "-o", str(exe)], capture_output=True, text=True)
        if build.returncode:
            print(build.stdout + build.stderr, end="")
            return 1
        result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
        print(result.stdout, end="")
        return 0 if result.returncode == 0 and result.stdout == "thread-time-yield: PASS\n" else 1


if __name__ == "__main__":
    raise SystemExit(main())
