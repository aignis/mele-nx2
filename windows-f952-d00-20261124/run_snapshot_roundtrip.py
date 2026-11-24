from pathlib import Path
import csv
import hashlib
import json
import os
import shutil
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
EXPECTED_D00_SHAS = {
    "buffer-b5.bin": "167ada34a16740f16c477235563f263fbd93536e14633af43cf949cd6d6af78e",
    "plane-1480197888.bin": "2095ce1ccb2466dbfc11800544beea7aa85f00e76eb0f346d8a5aeac06878906",
    "plane32-1480197888.bin": "3d95a0e4c98e7a7be08d0ea9c1e77ee7a4abe9e9ca598b9cfa6629d729f55b2c",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_bank(label: str, extra_args: list[str]) -> dict:
    d = ROOT / label
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    cache_dir = d / "driver-cache"
    cache_dir.mkdir()
    env = dict(
        os.environ,
        VK_INSTANCE_LAYERS="VK_LAYER_KHRONOS_validation",
        __GL_SHADER_DISK_CACHE="0",
        __GL_SHADER_DISK_CACHE_PATH=str(cache_dir),
    )
    env.pop("E3_OMIT_GUEST_BYTE", None)
    cmd = [str(EXE), str(CAPTURE), "--stop-after", "d00"] + extra_args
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
    got_shas = {}
    for row in rows:
        data = (d / row["file"]).read_bytes()
        assert len(data) == int(row["bytes"]), f"{label} size mismatch {row['file']}"
        digest = hashlib.sha256(data).hexdigest()
        assert digest == row["sha256"], f"{label} sha mismatch {row['file']}"
        got_shas[row["file"]] = digest
    assert got_shas == EXPECTED_D00_SHAS, f"{label} SHA mismatch vs 682b3a47: {got_shas}"
    print(f"RUN_OK {label} {elapsed:.2f}s shas=MATCH_682b3a47", flush=True)
    return {
        "label": label,
        "command": cmd,
        "seconds": round(elapsed, 3),
        "exit_code": r.returncode,
        "spirv_validations": 12,
        "vulkan_errors": 0,
        "device": [l for l in r.stdout.splitlines() if l.startswith("E3_DEVICE")],
        "snapshot_lines": [l for l in r.stdout.splitlines() if l.startswith("E3_SNAPSHOT_")],
        "resources": rows,
    }


def main() -> None:
    lib_sha = sha256_file(GCN_LIB)
    orig_sha = sha256_file(BANK_ORIG)
    exe_sha = sha256_file(EXE)
    test_sha = sha256_file(TEST_EXE)
    assert lib_sha == EXPECTED_LIB_SHA, f"gcn_recompiler.lib changed: {lib_sha}"
    assert orig_sha == EXPECTED_ORIG_SHA, f"bank_control.exe changed: {orig_sha}"

    # 1. Unit + negative tests (10/10)
    tr = subprocess.run([str(TEST_EXE)], cwd=ROOT, capture_output=True, text=True, timeout=30)
    (ROOT / "unit-tests.stdout.log").write_text(tr.stdout, encoding="utf-8")
    (ROOT / "unit-tests.stderr.log").write_text(tr.stderr, encoding="utf-8")
    assert tr.returncode == 0 and "ALL_F952_LOADER_TESTS_PASS (17/17)" in tr.stdout
    print("UNIT_TESTS_PASS 17/17", flush=True)

    # 2. Default mode check (unaltered)
    default_run = run_bank("oracle-default-d00", [])

    # 3. Snapshot roundtrip: dump pre-d00 snapshot, then reload in clean process and execute d00
    snap_dir = ROOT / "d00-input-snapshot"
    if snap_dir.exists():
        shutil.rmtree(snap_dir)
    dump_run = run_bank("snapshot-dump-d00", ["--dump-input-snapshot", str(snap_dir)])
    assert any("E3_SNAPSHOT_DUMPED" in l for l in dump_run["snapshot_lines"])
    snap_manifest = json.loads((snap_dir / "snapshot.json").read_text(encoding="utf-8"))
    assert snap_manifest["dispatch"] == "d00"
    assert len(snap_manifest["buffers"]) == 25 and len(snap_manifest["images"]) == 2

    load_run = run_bank("snapshot-load-d00", ["--load-input-snapshot", str(snap_dir)])
    assert any("E3_SNAPSHOT_LOADED" in l for l in load_run["snapshot_lines"])

    # Re-verify untouched baseline artifacts
    assert sha256_file(GCN_LIB) == EXPECTED_LIB_SHA
    assert sha256_file(BANK_ORIG) == EXPECTED_ORIG_SHA

    summary = {
        "identities": {
            "bank_f952_d00_exe_sha256": exe_sha,
            "test_f952_loader_exe_sha256": test_sha,
            "gcn_recompiler_lib_sha256": lib_sha,
            "bank_control_exe_original_sha256": orig_sha,
        },
        "expected_682b3a47_shas": EXPECTED_D00_SHAS,
        "unit_tests_lines": tr.stdout.strip().splitlines(),
        "snapshot_manifest_summary": {
            "dispatch": snap_manifest["dispatch"],
            "code_addr": snap_manifest["code_addr"],
            "buffer_count": len(snap_manifest["buffers"]),
            "image_count": len(snap_manifest["images"]),
        },
        "runs": [default_run, dump_run, load_run],
    }
    (ROOT / "d00-snapshot-roundtrip.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SNAPSHOT_ROUNDTRIP_ALL_PASS", flush=True)


if __name__ == "__main__":
    main()
