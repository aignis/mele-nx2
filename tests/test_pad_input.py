"""Virtual-pad contract test: me1_pad_set_buttons() -> scePadRead().

Compiles tests/hle/pad_contract.c with runtime/bare/libc_shims.c for the host and runs
the four states (neutral, CROSS+UP 0x4010, CIRCLE+DOWN 0x2040, release 0). Exit code 0
means every state matched. For the end-to-end QEMU/gdbstub version use
`python tools/send_pad_input.py --demo`.
"""
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile


def main() -> int:
    root = pathlib.Path(__file__).resolve().parents[1]
    out = root / "out" / "codex-pad"
    runs = out / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    run = pathlib.Path(tempfile.mkdtemp(prefix="run-", dir=runs))
    candidate = root / "runtime/bare/libc_shims.c"
    contract = root / "tests/hle/pad_contract.c"
    data = candidate.read_bytes()
    fixture = contract.read_bytes()
    (run / "candidate.c").write_bytes(data)
    (run / "contract.c").write_bytes(fixture)

    report = {
        "source": str(candidate),
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "contract_sha256": hashlib.sha256(fixture).hexdigest(),
        "artifact_directory": str(run),
        "cases": [],
        "production_modified": False,
    }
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
        report["result"] = "ERROR"
        (run / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        return 1

    result = subprocess.run([str(run / "contract.exe")], capture_output=True, text=True, timeout=10)
    print(result.stdout, end="")
    for line in result.stdout.splitlines():
        if ": PASS" in line or ": FAIL" in line:
            name, verdict = line.split(":", 1)
            report["cases"].append({"case": name, "result": verdict.strip().split()[0]})
    passed = result.returncode == 0 and "pad-contract: PASS" in result.stdout
    report["result"] = "PASS" if passed else "FAIL"
    if not passed:
        report["stdout"] = result.stdout
        report["stderr"] = result.stderr
        if result.stdout:
            print("(expected pad-contract: PASS)")
    (run / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print("artifacts: " + str(run))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
