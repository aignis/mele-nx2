#!/usr/bin/env python3
"""Recover T590 inputs and reproduce its link gate; never claim a game run.
Run from WSL: python3 tests/t590/recover.py OUTPUT --reproduce-link
OUTPUT must be outside Git. Exit 2 means a concrete prerequisite is missing.
"""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "out/t285"

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--reproduce-link", action="store_true")
    a = ap.parse_args()
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    receipt = {"task": "T590 (banco Vulkan real)", "commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "movie": "GLO_Relay_LOAD.bik", "movie_opened": False,
        "movie_end_reached": False, "crash_reproduced": False,
        "game_gpu_completion_confirmed": False, "shader_id": None,
        "shader_address": None, "evidence": {}, "blockers": []}
    for name in ["runtime-command.json", "runtime-build.log", "query-01/query.log",
                 "query-01/result.json", "compile-results.json", "support/results.json",
                 "query-01/vulkan-query"]:
        p = BASE / name
        if p.is_file():
            receipt["evidence"][str(p)] = {"sha256": sha(p), "bytes": p.stat().st_size}
    for name in ["compile-results.json", "support/results.json"]:
        rows = json.loads((BASE / name).read_text())
        receipt[name] = {"count": len(rows), "failed": sum(r["rc"] != 0 for r in rows)}
    binary = BASE / "host/lift-host"
    receipt["runtime_binary_exists"] = binary.is_file()
    if not binary.is_file():
        receipt["blockers"].append("T590 runtime ELF absent")
    query = (BASE / "query-01/query.log").read_text()
    receipt["recovered_device_query"] = query.strip()
    receipt["recovered_query_is_game_run"] = False
    runner = ROOT / "tests/t285_phase1/run.py"
    receipt["runner_sha256"] = sha(runner)
    receipt["runner_selects_lavapipe"] = "lvp_icd" in runner.read_text()
    if receipt["runner_selects_lavapipe"]:
        receipt["blockers"].append("Recovered ARM64 runner selects software lavapipe, not Windows NVIDIA GPU")
    layers = list((BASE / "sysroot/usr/share/vulkan/explicit_layer.d").glob("*.json"))
    receipt["arm64_layers"] = [str(p) for p in layers]
    if not any("KHRONOS_validation" in p.read_text() for p in layers):
        receipt["blockers"].append("ARM64 sysroot has no Khronos validation layer")
    cmd = json.loads((BASE / "runtime-command.json").read_text())
    receipt["link_command"] = cmd
    if a.reproduce_link:
        with (out / "link-repro.log").open("w") as f:
            try:
                result = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=90)
                receipt["link_rc"] = result.returncode
            except subprocess.TimeoutExpired:
                receipt["link_rc"] = "timeout90"
        log = (out / "link-repro.log").read_text()
        receipt["link_log_sha256"] = sha(out / "link-repro.log")
        receipt["undefined_symbols"] = sorted(set(re.findall(r"undefined reference to [`']([^'`]+)", log)))
        if receipt["link_rc"] != 0:
            receipt["blockers"].append("Runtime link failed: " + ", ".join(receipt["undefined_symbols"]))
    receipt["runtime_binary_exists_after_link"] = binary.is_file()
    receipt["sync_validation"] = "prepared on Windows only; no game submission validated"
    receipt["aftermath"] = {"enabled": False, "dump": None,
        "requirements_source": "https://docs.nvidia.com/nsight-aftermath/SDK/index.html",
        "integration_sequence": ["EnableGpuCrashDumps for Vulkan before vkCreateDevice",
          "Enable NV_device_diagnostics_config shader debug info and resource tracking",
          "Persist raw nv-gpudmp, nvdbg keyed by shader identifier, exact SPIR-V and build identity",
          "Persist decoded shaderDebugInfoUid, GPU fault address and shader instruction address when present",
          "Retain null for unavailable addresses; last submit is not causal proof"],
        "runtime_integration_blocked": True}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"receipt": str(out / "receipt.json"), "blockers": receipt["blockers"]}, indent=2))
    return 2 if receipt["blockers"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
