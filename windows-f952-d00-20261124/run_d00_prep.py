from pathlib import Path
import csv
import hashlib
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parent
BANK_REF = Path(r"V:\masseffect\me1-sw2\out\e3-windows-bank-20261124-0645")
GCN_LIB = Path(r"C:\Users\halco\e2-gcn-windows-20261124\build\gcn_recompiler.lib")
CAPTURE = BANK_REF / "generic-flip_001.me1cap"
BANK_ORIG = BANK_REF / "bank_control.exe"
EXE = ROOT / "bank_f952_d00.exe"
TEST_EXE = ROOT / "test_f952_loader.exe"

EXPECTED_LIB_SHA = "447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d"
EXPECTED_ORIG_SHA = "93010940f0ae48c192c1ff52b63fa62970c70ebf14b3cedb73d2873b42f8b359"
EXPECTED_CAP_SHA = "72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    lib_sha = sha256_file(GCN_LIB)
    orig_sha = sha256_file(BANK_ORIG)
    exe_sha = sha256_file(EXE)
    test_sha = sha256_file(TEST_EXE)
    assert lib_sha == EXPECTED_LIB_SHA, f"gcn_recompiler.lib changed: {lib_sha}"
    assert orig_sha == EXPECTED_ORIG_SHA, f"bank_control.exe changed: {orig_sha}"

    # 1. Run standalone unit + negative tests for f952 loader
    t0 = time.monotonic()
    tr = subprocess.run([str(TEST_EXE)], cwd=ROOT, capture_output=True, text=True, timeout=30)
    (ROOT / "unit-tests.stdout.log").write_text(tr.stdout, encoding="utf-8")
    (ROOT / "unit-tests.stderr.log").write_text(tr.stderr, encoding="utf-8")
    assert tr.returncode == 0 and "ALL_F952_LOADER_TESTS_PASS" in tr.stdout, (
        f"unit tests failed rc={tr.returncode}\n{tr.stdout}\n{tr.stderr}"
    )
    unit_summary = {
        "exit_code": tr.returncode,
        "seconds": round(time.monotonic() - t0, 3),
        "executable_sha256": test_sha,
        "lines": tr.stdout.strip().splitlines(),
    }
    print("UNIT_TESTS_PASS", len(unit_summary["lines"]), flush=True)

    # 2. Run Oracle A/A in --stop-after d00 mode (two fresh processes)
    runs = []
    for label in ["oracle-A-d00", "oracle-B-d00"]:
        d = ROOT / label
        d.mkdir(exist_ok=True)
        cache_dir = d / "driver-cache"
        cache_dir.mkdir(exist_ok=True)
        env = dict(
            os.environ,
            VK_INSTANCE_LAYERS="VK_LAYER_KHRONOS_validation",
            __GL_SHADER_DISK_CACHE="0",
            __GL_SHADER_DISK_CACHE_PATH=str(cache_dir),
        )
        env.pop("E3_OMIT_GUEST_BYTE", None)
        cmd = [str(EXE), str(CAPTURE), "--stop-after", "d00"]
        t = time.monotonic()
        r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=90)
        elapsed = time.monotonic() - t
        (d / "stdout.log").write_text(r.stdout, encoding="utf-8")
        (d / "stderr.log").write_text(r.stderr, encoding="utf-8")
        log = r.stdout + "\n" + r.stderr
        assert r.returncode == 0, f"{label} failed rc={r.returncode}:\n{r.stderr}"
        assert "E3_COMPLETE" in log and "subgroup=32" in log and "stop=d00" in log, f"{label} missing markers"
        for bad in ["VUID-", "Validation Error", "UNRESOLVED", "UNBOUND", "E3_EXCEPTION"]:
            assert bad not in log, f"{label} had {bad}"
        vals = sorted(d.glob("val-d*.log"))
        assert len(vals) == 12 and all(v.stat().st_size == 0 for v in vals), f"{label} spirv-val failed"

        rows = list(csv.DictReader((d / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
        assert any(row["kind"] == "buffer" for row in rows), f"{label} missing written buffer"
        assert any(row["kind"] == "plane" for row in rows), f"{label} missing Y plane"
        for row in rows:
            data = (d / row["file"]).read_bytes()
            assert len(data) == int(row["bytes"]), f"{label} size mismatch {row['file']}"
            assert hashlib.sha256(data).hexdigest() == row["sha256"], f"{label} sha mismatch {row['file']}"

        runs.append({
            "label": label,
            "command": cmd,
            "seconds": round(elapsed, 3),
            "exit_code": r.returncode,
            "spirv_validations": 12,
            "vulkan_errors": 0,
            "device": [l for l in r.stdout.splitlines() if l.startswith("E3_DEVICE")],
            "resources": rows,
            "module_hashes": {f.name: sha256_file(f) for f in sorted(d.glob("module-d*.spv"))},
        })
        print(f"RUN_OK {label} {elapsed:.2f}s resources={len(rows)}", flush=True)

    # 3. Compare A vs B byte-for-byte
    a_dir = ROOT / "oracle-A-d00"
    b_dir = ROOT / "oracle-B-d00"
    ma = runs[0]["resources"]
    mb = runs[1]["resources"]
    assert len(ma) == len(mb)
    comparisons = []
    for ra, rb in zip(ma, mb):
        assert ra == rb, f"resource metadata differs: {ra} vs {rb}"
        xa = (a_dir / ra["file"]).read_bytes()
        xb = (b_dir / rb["file"]).read_bytes()
        diff_bytes = sum(u != v for u, v in zip(xa, xb)) if xa != xb else 0
        assert diff_bytes == 0, f"A/A diverged on {ra['file']}: {diff_bytes} bytes"
        comparisons.append({
            "kind": ra["kind"],
            "file": ra["file"],
            "base": int(ra["base"]),
            "bytes": int(ra["bytes"]),
            "width": int(ra["width"]),
            "height": int(ra["height"]),
            "pitch": int(ra["pitch"]),
            "extent_w": int(ra["extent_w"]),
            "extent_h": int(ra["extent_h"]),
            "channels": int(ra["channels"]),
            "sha256": ra["sha256"],
            "different_bytes": 0,
            "coverage_fraction": 1.0,
        })
    assert runs[0]["module_hashes"] == runs[1]["module_hashes"], "A/A module SPIR-V hashes differ"

    # 4. End-to-end CLI negative test with --external-f952 (missing guest_va)
    neg_pkg = ROOT / "neg-pkg-missing-va"
    neg_pkg.mkdir(exist_ok=True)
    # Reuse valid d00 SPIR-V from oracle-A-d00 so spirv-val passes and rejection happens in the ABI matcher
    (neg_pkg / "d00_f952.spv").write_bytes((a_dir / "module-d0.spv").read_bytes())
    neg_meta = {
        "push_data": {"size_bytes": 120, "ud_regs_offset": 16, "buf_offsets_offset": 80, "ud_mask": "0x0001"},
        "runtime_info": {"code_addr": "0x56e34800", "subgroup_size": 32, "workgroup_size": [64, 1, 1]},
        "bindings": [
            {"spirv_binding": 0, "kind": "storage_buffer", "guest_va": "0xdeadbeef00", "size_bytes": 1152, "access": "read", "format": "raw"},
        ],
    }
    (neg_pkg / "d00_metadata.json").write_text(json.dumps(neg_meta, indent=2), encoding="utf-8")
    neg_run_dir = ROOT / "neg-cli-missing-va"
    neg_run_dir.mkdir(exist_ok=True)
    nr = subprocess.run(
        [str(EXE), str(CAPTURE), "--stop-after", "d00", "--external-f952", str(neg_pkg)],
        cwd=neg_run_dir,
        env=dict(os.environ, VK_INSTANCE_LAYERS="VK_LAYER_KHRONOS_validation"),
        capture_output=True,
        text=True,
        timeout=90,
    )
    (neg_run_dir / "stdout.log").write_text(nr.stdout, encoding="utf-8")
    (neg_run_dir / "stderr.log").write_text(nr.stderr, encoding="utf-8")
    assert nr.returncode == 20 and "E3_EXCEPTION" in nr.stderr and "f952" in nr.stderr, (
        f"CLI negative test did not reject cleanly: rc={nr.returncode}\n{nr.stderr}"
    )
    print("CLI_NEGATIVE_PASS", nr.stderr.strip(), flush=True)

    # Re-verify untouched baseline artifacts
    assert sha256_file(GCN_LIB) == EXPECTED_LIB_SHA
    assert sha256_file(BANK_ORIG) == EXPECTED_ORIG_SHA

    summary = {
        "identities": {
            "bank_f952_d00_exe_sha256": exe_sha,
            "test_f952_loader_exe_sha256": test_sha,
            "gcn_recompiler_lib_sha256": lib_sha,
            "bank_control_exe_original_sha256": orig_sha,
            "capture_expected_sha256": EXPECTED_CAP_SHA,
        },
        "unit_tests": unit_summary,
        "oracle_d00_aa_runs": runs,
        "oracle_d00_aa_comparisons": comparisons,
        "cli_negative_missing_va": {
            "exit_code": nr.returncode,
            "stderr": nr.stderr.strip(),
        },
    }
    (ROOT / "d00-prep-results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("ALL_CHECKS_PASS", flush=True)


if __name__ == "__main__":
    main()
