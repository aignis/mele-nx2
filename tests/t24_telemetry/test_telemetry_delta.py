#!/usr/bin/env python3
"""T24: build/run, persistence and delta reading from two valid samples.

The bank compiles the real lift_session.c with ASan/UBSan and no -DNDEBUG,
runs two controlled samples through the ported dedicated telemetry sink and
reads the persisted t8-telemetry.log back. A no-attach control proves that a
missing sink is surfaced as sample failure instead of a silent write.
"""
import json, re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
src = root / "runtime/switch/source"
exe = out / "telemetry_delta"
subprocess.run(["cc", "-std=c11", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
                "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                "-I" + str(src), str(root / "tests/t24_telemetry/driver.c"),
                str(src / "lift_session.c"), "-o", str(exe)], check=True)

identity = "build=0123456789abcdef0123456789abcdef run=00000000000011110000000000002222"
log = out / "t8-telemetry.log"; log.unlink(missing_ok=True)
(out / "t24.partial").unlink(missing_ok=True)
subprocess.run([str(exe), str(log), "normal"], cwd=out, check=True)
lines = log.read_text().splitlines()
assert lines[0].startswith("RUN_BEGIN ") and lines[-1].startswith("RUN_END "), lines
assert all(identity in line for line in lines), lines
samples = [line for line in lines if " SAMPLER " in line]
assert len(samples) == 2, samples

def fields(line):
    return {k: v for k, v in re.findall(r"(\w+)=([^\s]+)", line)}

first, second = fields(samples[0]), fields(samples[1])
assert first["seq"] == "1" and second["seq"] == "2", (first, second)
assert first["tick"] == "1000" and second["tick"] == "2000"
assert first["errno"] == "0" and second["errno"] == "0"
assert first["snapshot_busy"] == "0" and first["snapshot_error"] == "0"
assert "frames=100 " in samples[0] and "frames=300 " in samples[1], samples
delta = {"frames": int(second["frames"]) - int(first["frames"]),
         "F_ns": int(second["F_ns"]) - int(first["F_ns"])}
assert delta == {"frames": 200, "F_ns": 1000000}, delta

# Negative control: without an attached sink the samples must fail and no
# telemetry file may be created.
log2 = out / "never.log"; log2.unlink(missing_ok=True)
subprocess.run([str(exe), str(log2), "no-attach"], cwd=out, check=True)
assert not log2.exists()

result = {"status": "PASS", "identity": identity, "samples": 2,
          "seq": [first["seq"], second["seq"]],
          "ticks": [first["tick"], second["tick"]], "delta": delta,
          "no_attach_control": "samples_failed_without_file",
          "sanitizers": "address,undefined (no -DNDEBUG)",
          "log": str(log), "log_sha256": __import__("hashlib").sha256(log.read_bytes()).hexdigest()}
(out / "telemetry-delta.json").write_text(json.dumps(result, indent=2) + "\n")
print("T24_TELEMETRY_BANK_PASS", json.dumps(delta), flush=True)
