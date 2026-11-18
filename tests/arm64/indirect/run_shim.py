#!/usr/bin/env python3
"""Verify HLE guest RET consumption and snapshot storage in isolated QEMU."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def publish(report: dict, args) -> None:
    report["artifact_directory"] = str(args.out)
    text = json.dumps(report, indent=2) + "\n"
    (args.out / "verification.json").write_text(text, encoding="utf-8")
    # Multiple agents may invoke the same script. Keep artifacts unique and
    # publish only a complete latest report, never partially overwrite a reader.
    latest = args.output_root / (args.out.name + "-verification.tmp")
    latest.write_text(text, encoding="utf-8")
    os.replace(latest, args.output_root / "verification.json")


def execute(label: str, bridge: Path, args, negative: bool) -> dict:
    source = Path(__file__).resolve().parent
    elf = args.out / (label + ".elf")
    # Freeze the exact bytes under test: the other agent may edit production code.
    source_bytes = bridge.read_bytes()
    captured = args.out / (label + "-input.S")
    captured.write_bytes(source_bytes)
    main_object = args.out / (label + "-main.o")
    # Limit only the C harness to GPRs; assembly deliberately tests FP/SIMD state.
    subprocess.run([str(args.clang), "--target=aarch64-none-elf", "-march=armv8.2-a", "-ffreestanding", "-fno-builtin", "-mgeneral-regs-only", "-O2", "-Wall", "-Wextra", "-Werror", "-c", str(source / "shim_check.c"), "-o", str(main_object)], check=True, capture_output=True)
    command = [str(args.clang), "--target=aarch64-none-elf", "-march=armv8.2-a", "-nostdlib", "-fuse-ld=lld", "-I", str(bridge.parent), "-Wl,-T," + str(source / "link.ld"), str(source / "start.S"), str(source / "shim_fixture.S"), str(captured), str(main_object), "-o", str(elf)]
    subprocess.run(command, check=True, capture_output=True)
    qemu = [str(args.qemu), "-M", "virt", "-cpu", "max", "-m", "128", "-nographic", "-monitor", "none", "-nic", "none", "-semihosting-config", "enable=on,target=native", "-kernel", str(elf)]
    timed_out = False
    code = None
    try:
        result = subprocess.run(qemu, stdin=subprocess.DEVNULL, capture_output=True, timeout=args.seconds, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        output, error, code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        output, error = exc.stdout or b"", exc.stderr or b""
    (args.out / (label + ".stdout.log")).write_bytes(output)
    (args.out / (label + ".stderr.log")).write_bytes(error)
    text = output.decode("utf-8", "replace")
    if negative:
        passed = not timed_out and code == 1 and "RESULT: FAIL" in text and "FAIL direct RSP 1" in text and "FAIL external RSP 1" in text
    else:
        passed = not timed_out and code == 0 and "RESULT: PASS" in text
    print(label + ": " + ("PASS" if passed else "FAIL"))
    # Broken candidates can write arbitrary UART bytes; never let the Windows
    # console codec abort the diagnostic or leave an old result file behind.
    print(text.encode("ascii", "backslashreplace").decode("ascii"), end="")
    return dict(case=label, source=str(bridge), captured_source=str(captured), source_sha256=hashlib.sha256(source_bytes).hexdigest(),
                expected="both guest RSP routes fail and exit 1" if negative else "two repeated HLE routes, snapshot layout and returns pass",
                timed_out=timed_out, exit_code=code, result="PASS" if passed else "FAIL")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clang", type=Path, default=Path("C:/Program Files/LLVM/bin/clang.exe"))
    ap.add_argument("--qemu", type=Path, default=Path("C:/Program Files/qemu/qemu-system-aarch64.exe"))
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--seconds", type=float, default=3)
    ap.add_argument("--observed", type=Path, help="optional captured production bridge to reproduce the old bug")
    ap.add_argument("--candidate", type=Path, help="also test a repaired production bridge")
    args = ap.parse_args()
    if args.seconds <= 0 or args.seconds > 30: ap.error("seconds must be >0 and <=30")
    args.output_root = args.out.resolve()
    runs = args.output_root / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    args.out = Path(tempfile.mkdtemp(prefix="run-", dir=runs))
    print("artifacts: " + str(args.out))
    source = Path(__file__).resolve().parent
    cases = []
    try:
        cases.append(execute("observed", (args.observed or source / "observed_shim_bridge.S").resolve(), args, True))
        cases.append(execute("reference", source / "reference_shim_bridge.S", args, False))
        if args.candidate: cases.append(execute("candidate", args.candidate.resolve(), args, False))
    except (OSError, subprocess.CalledProcessError) as exc:
        publish(dict(result="ERROR", error=str(exc), cases=cases), args)
        if isinstance(exc, subprocess.CalledProcessError): print((exc.stderr or b"").decode("utf-8", "replace"))
        ap.exit(1, str(exc) + "\n")
    report = dict(result="PASS" if all(c["result"] == "PASS" for c in cases) else "FAIL", cases=cases,
                  strict_link=True, game_data_used=False, qemu_networking=False)
    publish(report, args)
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
