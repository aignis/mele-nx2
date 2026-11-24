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
F952_PKG = Path(r"C:\Users\halco\e2-f952-bink-20261124\d00")
EXE = ROOT / "bank_f952_d00.exe"
TEST_EXE = ROOT / "test_f952_loader.exe"

EXPECTED_LIB_SHA = "447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d"
EXPECTED_ORIG_SHA = "93010940f0ae48c192c1ff52b63fa62970c70ebf14b3cedb73d2873b42f8b359"
EXPECTED_F952_SPV_SHA = "54fa48bc37bda024534ecf5679660b917ef9ad0091a27559209e2ea6b36a0c62"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_case(out_root: Path, label: str, extra_args: list[str], expect_external: bool) -> dict:
    d = out_root / label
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
    r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=120)
    elapsed = time.monotonic() - t
    (d / "stdout.log").write_text(r.stdout, encoding="utf-8")
    (d / "stderr.log").write_text(r.stderr, encoding="utf-8")
    log = r.stdout + "\n" + r.stderr
    assert r.returncode == 0, f"{label} failed rc={r.returncode}:\n{r.stderr}"
    assert "E3_COMPLETE" in log and "subgroup=32" in log and "stop=d00" in log, f"{label} missing markers"
    for bad in ["[ VUID-", "Validation Error", "Validation Warning", "UNRESOLVED", "UNBOUND", "E3_EXCEPTION"]:
        assert bad not in log, f"{label} had {bad}"
    vals = sorted(d.glob("val-d*.log"))
    assert len(vals) == 12 and all(v.stat().st_size == 0 for v in vals), f"{label} oracle spirv-val failed"
    ext_vals = sorted(d.glob("val-external-*.log"))
    if expect_external:
        assert len(ext_vals) == 1 and ext_vals[0].stat().st_size == 0, f"{label} external spirv-val failed"
        assert "E3_F952_DISPATCH dispatch=0" in r.stdout, f"{label} did not execute f952 dispatch"

    rows = list(csv.DictReader((d / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
    for row in rows:
        data = (d / row["file"]).read_bytes()
        assert len(data) == int(row["bytes"]), f"{label} size mismatch {row['file']}"
        assert hashlib.sha256(data).hexdigest() == row["sha256"], f"{label} sha mismatch {row['file']}"
    print(f"RUN_OK {label} {elapsed:.2f}s resources={len(rows)}", flush=True)
    return {
        "label": label,
        "command": cmd,
        "seconds": round(elapsed, 3),
        "exit_code": r.returncode,
        "spirv_validations": len(vals) + len(ext_vals),
        "vulkan_errors": 0,
        "device": [l for l in r.stdout.splitlines() if l.startswith("E3_DEVICE")],
        "f952_lines": [l for l in r.stdout.splitlines() if l.startswith("E3_F952_")],
        "resources": rows,
    }


def compare_pair(out_root: Path, left_label: str, right_label: str, left_rows: list[dict], right_rows: list[dict]) -> list[dict]:
    assert len(left_rows) == len(right_rows)
    comps = []
    for rl, rr in zip(left_rows, right_rows):
        assert rl["file"] == rr["file"] and rl["bytes"] == rr["bytes"] and rl["kind"] == rr["kind"]
        xl = (out_root / left_label / rl["file"]).read_bytes()
        xr = (out_root / right_label / rr["file"]).read_bytes()
        if xl == xr:
            diff_bytes = 0
            first_off = None
            first_left = None
            first_right = None
            first_texel = None
        else:
            diff_bytes = sum(a != b for a, b in zip(xl, xr))
            first_off = next(i for i, (a, b) in enumerate(zip(xl, xr)) if a != b)
            first_left = xl[first_off]
            first_right = xr[first_off]
            first_texel = None
            w = int(rl["width"])
            if rl["kind"] == "plane" and w > 0:
                first_texel = {"x": first_off % w, "y": first_off // w, "left_u8": first_left, "right_u8": first_right}
            elif rl["kind"] == "plane32" and w > 0:
                px = first_off // 4
                lv = int.from_bytes(xl[px * 4 : px * 4 + 4], "little")
                rv = int.from_bytes(xr[px * 4 : px * 4 + 4], "little")
                first_texel = {"x": px % w, "y": px // w, "left_u32": lv, "right_u32": rv}
        comps.append({
            "comparison": f"{left_label}-vs-{right_label}",
            "kind": rl["kind"],
            "file": rl["file"],
            "base": int(rl["base"]),
            "bytes": int(rl["bytes"]),
            "width": int(rl["width"]),
            "height": int(rl["height"]),
            "pitch": int(rl["pitch"]),
            "extent_w": int(rl["extent_w"]),
            "extent_h": int(rl["extent_h"]),
            "channels": int(rl["channels"]),
            "sha256_left": rl["sha256"],
            "sha256_right": rr["sha256"],
            "different_bytes": diff_bytes,
            "first_difference_offset": first_off,
            "first_left_byte": first_left,
            "first_right_byte": first_right,
            "first_texel": first_texel,
        })
    return comps


def main() -> None:
    # Verify read-only inputs before running
    lib_sha = sha256_file(GCN_LIB)
    orig_sha = sha256_file(BANK_ORIG)
    spv_sha = sha256_file(F952_PKG / "d00_f952.spv")
    meta_sha = sha256_file(F952_PKG / "d00_metadata.json")
    assert lib_sha == EXPECTED_LIB_SHA
    assert orig_sha == EXPECTED_ORIG_SHA
    assert spv_sha == EXPECTED_F952_SPV_SHA, f"d00_f952.spv SHA mismatch: {spv_sha}"

    # Verify 17/17 unit/negative tests
    tr = subprocess.run([str(TEST_EXE)], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert tr.returncode == 0 and "ALL_F952_LOADER_TESTS_PASS (17/17)" in tr.stdout
    print("UNIT_TESTS_PASS 17/17", flush=True)

    out_root = ROOT / "d00-f952-vs-oracle"
    out_root.mkdir(exist_ok=True)

    oracle = run_case(out_root, "oracle-d00", [], expect_external=False)
    f952_a = run_case(out_root, "f952-A-d00", ["--external-f952", str(F952_PKG)], expect_external=True)
    f952_b = run_case(out_root, "f952-B-d00", ["--external-f952", str(F952_PKG)], expect_external=True)

    aa_f952 = compare_pair(out_root, "f952-A-d00", "f952-B-d00", f952_a["resources"], f952_b["resources"])
    assert all(c["different_bytes"] == 0 for c in aa_f952), f"f952 A/A diverged: {aa_f952}"
    oracle_vs_a = compare_pair(out_root, "oracle-d00", "f952-A-d00", oracle["resources"], f952_a["resources"])
    oracle_vs_b = compare_pair(out_root, "oracle-d00", "f952-B-d00", oracle["resources"], f952_b["resources"])

    # Verify read-only inputs untouched after runs
    assert sha256_file(F952_PKG / "d00_f952.spv") == spv_sha
    assert sha256_file(F952_PKG / "d00_metadata.json") == meta_sha
    assert sha256_file(GCN_LIB) == EXPECTED_LIB_SHA
    assert sha256_file(BANK_ORIG) == EXPECTED_ORIG_SHA

    result = {
        "identities": {
            "bank_f952_d00_exe_sha256": sha256_file(EXE),
            "test_f952_loader_exe_sha256": sha256_file(TEST_EXE),
            "gcn_recompiler_lib_sha256": lib_sha,
            "bank_control_exe_original_sha256": orig_sha,
            "e2_d00_f952_spv_sha256": spv_sha,
            "e2_d00_metadata_json_sha256": meta_sha,
        },
        "runs": [oracle, f952_a, f952_b],
        "comparisons": {
            "f952_AA": aa_f952,
            "oracle_vs_f952_A": oracle_vs_a,
            "oracle_vs_f952_B": oracle_vs_b,
        },
    }
    (out_root / "d00-f952-vs-oracle.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for c in oracle_vs_a:
        print(
            f"COMPARE {c['file']} diff_bytes={c['different_bytes']} first_off={c['first_difference_offset']} "
            f"texel={c['first_texel']} left={c['sha256_left'][:12]} right={c['sha256_right'][:12]}",
            flush=True,
        )
    print("D00_F952_VS_ORACLE_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
