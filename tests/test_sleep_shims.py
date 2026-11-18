"""Deadline-based sleep shims contract test.

Compiles tests/hle/sleep_contract.c with runtime/bare/libc_shims.c for the host and runs
it (sceKernelNanosleep, usleep, sleep: return 0 and wait at least the requested
HLE time). Exit code 0 means
every case passed.
"""
import pathlib
import shutil
import subprocess
import tempfile


def main() -> int:
    root = pathlib.Path(__file__).resolve().parents[1]
    runs = root / "out" / "codex-sleep" / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    run = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=runs))
    shutil.copyfile(root / "runtime/bare/libc_shims.c", run / "candidate.c")
    shutil.copyfile(root / "tests/hle/sleep_contract.c", run / "contract.c")
    clang = shutil.which("clang") or "C:/Program Files/LLVM/bin/clang.exe"
    build = subprocess.run(
        [clang, "-std=c11", "-O2", "-fno-builtin", "-Wall", "-Wextra", "-Werror",
         "-Wno-unused-variable", "-D_CRT_SECURE_NO_WARNINGS",
         str(run / "contract.c"), str(run / "candidate.c"),
         "-o", str(run / "contract.exe")],
        capture_output=True, text=True)
    (run / "build.log").write_text(build.stdout + build.stderr, encoding="utf8")
    if build.returncode:
        print("compile failed; see " + str(run / "build.log"))
        return 1
    result = subprocess.run([str(run / "contract.exe")], capture_output=True, text=True, timeout=10)
    print(result.stdout, end="")
    return 0 if result.returncode == 0 and "sleep-contract: PASS" in result.stdout else 1


if __name__ == "__main__":
    raise SystemExit(main())
