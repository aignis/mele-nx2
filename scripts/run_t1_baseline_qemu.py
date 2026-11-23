"""Build and run the unchanged 9ca95d7 host bench with run26 CPU objects."""
import argparse
import hashlib
import json
import os
import re
import signal
import struct
import subprocess
import time
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--reuse-build", type=Path, help="Reuse only this baseline build; never use variant objects")
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--revision", required=True, help="Git Windows rev-parse HEAD; WSL cannot read Windows worktree gitdir")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    shared = root.parent.parent
    historical = shared / "out/wt-e1-integrated-ui-movie"
    mapfile = historical / "runtime/switch/build-runtime-lift-c42-toc-yield-integrated-ui-movie-gfx/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.map"
    cpu = [x for x in re.findall(r"^LOAD (.+)$", mapfile.read_text(), re.M) if re.search(r"code_\d+\.o$|guest_modules_synth.o$", x)]
    assert len(cpu) == 466 and len(set(cpu)) == 466
    args.out.mkdir(parents=True, exist_ok=False)
    build = args.reuse_build or args.out / "build"
    build.mkdir(exist_ok=bool(args.reuse_build))
    result = dict(source_revision=args.revision,
        build_quota=4096, reused_build=str(args.reuse_build) if args.reuse_build else None, host_adapter="runtime/host at 9ca95d7; no Horizon renderer or native keyboard",
        cpu_inputs=[dict(path=p, sha256=sha(p)) for p in cpu], map=dict(path=str(mapfile), sha256=sha(mapfile)))
    command = ["make", "-j4", "all", "BUILD="+str(build), "ARTIFACT_ROOT="+str(historical), "CORPUS="+" ".join(cpu),
        "OODLE=1", "HEAP=1", "RENDER_STATS=1", "IO_HLE=1", "EXTRA_CFLAGS=-DLIFT_YIELD_QUOTA=4096"]
    result["build_command"] = command
    start = time.monotonic()
    with (args.out / "build.log").open("w") as log:
        done = subprocess.run(command, cwd=root / "runtime/host", stdout=log, stderr=subprocess.STDOUT)
    result["build_rc"] = done.returncode
    result["build_seconds"] = time.monotonic()-start
    if done.returncode:
        result["status"] = "BASELINE_BUILD_FAILED_NO_VARIANTS"
    else:
        elf = build / "lift-host"
        result["elf_sha256"] = sha(elf)
        nm = subprocess.check_output(["aarch64-linux-gnu-nm", "-S", "--defined-only", str(elf)], text=True)
        symbol = next(line for line in nm.splitlines() if line.endswith(" lift_yield_quota"))
        address = int(symbol.split()[0], 16)
        raw = elf.read_bytes()
        phoff = struct.unpack_from("<Q", raw, 32)[0]
        size, count = struct.unpack_from("<HH", raw, 54)
        for i in range(count):
            ptype, flags, off, va, pa, filesz, memsz, align = struct.unpack_from("<IIQQQQQQ", raw, phoff+i*size)
            if ptype == 1 and va <= address < va+filesz:
                result["elf_quota"] = struct.unpack_from("<I", raw, off+address-va)[0]
                break
        assert result["elf_quota"] == 4096
        envs = dict(ME1_ENTRY="0x80", ME1_YIELD_QUOTA="4096", ME1_HLE_LIMIT="200000000", ME1_STOP_AT_PLACEHOLDER="0",
            ME1_GUEST_IMAGE=str(shared / "out/lift/guest_image.bin"), ME1_HEAP_ALLOC="1", ME1_RENDER_STATS="1")
        command = ["qemu-aarch64-static", "-cpu", "max"]
        for key, val in envs.items():
            command += ["-E", key+"="+val]
        command += [str(elf)]
        result["qemu_command"] = command
        result["timeout_seconds"] = args.seconds
        start = time.monotonic()
        with (args.out / "qemu.log").open("w") as log:
            proc = subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                result["qemu_rc"] = proc.wait(timeout=args.seconds)
            except subprocess.TimeoutExpired:
                result["timeout"] = True
                os.killpg(proc.pid, signal.SIGINT)
                try:
                    result["qemu_rc"] = proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    result["qemu_rc"] = proc.wait()
        result["qemu_seconds"] = time.monotonic()-start
        text = (args.out / "qemu.log").read_text(errors="replace")
        result["effective_quota_logged"] = re.findall(r"LIFT_YIELD_QUOTA (\d+)", text)
        result["status"] = "BASELINE_EXECUTED_REVIEW_LOG_NO_VARIANTS"
    for file in ("build.log", "qemu.log"):
        if (args.out / file).exists():
            result[file] = dict(sha256=sha(args.out/file), bytes=(args.out/file).stat().st_size)
    (args.out / "result.json").write_text(json.dumps(result, indent=2)+"\n")
    print(result["status"], "build_rc", result["build_rc"], flush=True)


if __name__ == "__main__":
    main()
