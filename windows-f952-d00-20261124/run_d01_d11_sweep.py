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
F952_ROOT = Path(r"C:\Users\halco\e2-f952-bink-20261124")
EXE = ROOT / "bank_f952_d00.exe"
TEST_EXE = ROOT / "test_f952_loader.exe"

EXPECTED_LIB_SHA = "447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d"
EXPECTED_ORIG_SHA = "93010940f0ae48c192c1ff52b63fa62970c70ebf14b3cedb73d2873b42f8b359"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_bank(out_root: Path, label: str, stop_tag: str, extra_args: list[str], expect_ext_count: int) -> dict:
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
    cmd = [str(EXE), str(CAPTURE), "--stop-after", stop_tag] + extra_args
    t = time.monotonic()
    r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=120)
    elapsed = time.monotonic() - t
    (d / "stdout.log").write_text(r.stdout, encoding="utf-8")
    (d / "stderr.log").write_text(r.stderr, encoding="utf-8")
    log = r.stdout + "\n" + r.stderr
    assert r.returncode == 0, f"{label} failed rc={r.returncode}:\n{r.stderr}"
    assert "E3_COMPLETE" in log and "subgroup=32" in log and f"stop={stop_tag}" in log, f"{label} missing markers"
    for bad in ["[ VUID-", "Validation Error", "Validation Warning", "UNRESOLVED", "UNBOUND", "E3_EXCEPTION"]:
        assert bad not in log, f"{label} had {bad}"
    vals = sorted(d.glob("val-d*.log"))
    assert len(vals) == 12 and all(v.stat().st_size == 0 for v in vals), f"{label} oracle spirv-val failed"
    ext_vals = sorted(d.glob("val-external-*.log"))
    assert len(ext_vals) == expect_ext_count and all(v.stat().st_size == 0 for v in ext_vals), (
        f"{label} external spirv-val mismatch: got {len(ext_vals)}, expected {expect_ext_count}"
    )

    rows = list(csv.DictReader((d / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
    for row in rows:
        data = (d / row["file"]).read_bytes()
        assert len(data) == int(row["bytes"]), f"{label} size mismatch {row['file']}"
        assert hashlib.sha256(data).hexdigest() == row["sha256"], f"{label} sha mismatch {row['file']}"
    return {
        "label": label,
        "stop": stop_tag,
        "command": cmd,
        "seconds": round(elapsed, 3),
        "exit_code": r.returncode,
        "spirv_validations": len(vals) + len(ext_vals),
        "vulkan_errors": 0,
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
            ch = int(rl["channels"]) if int(rl["channels"]) > 0 else 1
            if rl["kind"] == "plane" and w > 0:
                px = first_off // ch
                first_texel = {"x": px % w, "y": px // w, "channel": first_off % ch, "left_u8": first_left, "right_u8": first_right}
            elif rl["kind"] == "plane32" and w > 0:
                el = first_off // 4
                px = el // ch
                lv = int.from_bytes(xl[el * 4 : el * 4 + 4], "little")
                rv = int.from_bytes(xr[el * 4 : el * 4 + 4], "little")
                first_texel = {"x": px % w, "y": px // w, "channel": el % ch, "left_u32": lv, "right_u32": rv}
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
    lib_sha = sha256_file(GCN_LIB)
    orig_sha = sha256_file(BANK_ORIG)
    assert lib_sha == EXPECTED_LIB_SHA
    assert orig_sha == EXPECTED_ORIG_SHA

    # Record read-only hashes of all E2 d00..d11 packages before running
    pkg_shas_before = {}
    for i in range(12):
        tag = f"d{i:02d}"
        pkg_shas_before[tag] = {
            "spv_sha256": sha256_file(F952_ROOT / tag / f"{tag}_f952.spv"),
            "meta_sha256": sha256_file(F952_ROOT / tag / f"{tag}_metadata.json"),
        }

    tr = subprocess.run([str(TEST_EXE)], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert tr.returncode == 0 and "ALL_F952_LOADER_TESTS_PASS (17/17)" in tr.stdout
    print("UNIT_TESTS_PASS 17/17", flush=True)

    out_root = ROOT / "d01-d11-sweep"
    out_root.mkdir(exist_ok=True)

    sweep_rows = []
    first_divergent = None
    isolation = None
    d11_aa = None

    for i in range(0, 12):
        tag = f"d{i:02d}"
        oracle = run_bank(out_root, f"oracle-{tag}", tag, [], expect_ext_count=0)
        f952 = run_bank(out_root, f"f952-{tag}", tag, ["--external-f952-root", str(F952_ROOT)], expect_ext_count=i + 1)
        comps = compare_pair(out_root, f"oracle-{tag}", f"f952-{tag}", oracle["resources"], f952["resources"])
        total_diffs = sum(c["different_bytes"] for c in comps)
        sweep_rows.append({
            "dispatch": tag,
            "oracle_seconds": oracle["seconds"],
            "f952_seconds": f952["seconds"],
            "oracle_spirv_validations": oracle["spirv_validations"],
            "f952_spirv_validations": f952["spirv_validations"],
            "vulkan_errors": 0,
            "total_different_bytes": total_diffs,
            "comparisons": comps,
        })
        print(f"SWEEP {tag}: resources={len(comps)} total_diff_bytes={total_diffs} oracle={oracle['seconds']}s f952={f952['seconds']}s", flush=True)

        if total_diffs > 0 and first_divergent is None:
            first_divergent = tag
            print(f"FIRST_DIVERGENT={tag} -> launching snapshot isolation + f952 A/A", flush=True)
            snap_dir = out_root / f"iso-{tag}-input-snapshot"
            if snap_dir.exists():
                shutil.rmtree(snap_dir)
            iso_dump = run_bank(out_root, f"iso-{tag}-dump", tag, ["--dump-input-snapshot", str(snap_dir)], expect_ext_count=0)
            iso_ora = run_bank(out_root, f"iso-{tag}-oracle", tag, ["--load-input-snapshot", str(snap_dir)], expect_ext_count=0)
            iso_fA = run_bank(
                out_root,
                f"iso-{tag}-f952-A",
                tag,
                ["--load-input-snapshot", str(snap_dir), "--external-f952", str(F952_ROOT / tag), "--external-dispatch", tag],
                expect_ext_count=1,
            )
            iso_fB = run_bank(
                out_root,
                f"iso-{tag}-f952-B",
                tag,
                ["--load-input-snapshot", str(snap_dir), "--external-f952", str(F952_ROOT / tag), "--external-dispatch", tag],
                expect_ext_count=1,
            )
            iso_aa = compare_pair(out_root, f"iso-{tag}-f952-A", f"iso-{tag}-f952-B", iso_fA["resources"], iso_fB["resources"])
            iso_ovf = compare_pair(out_root, f"iso-{tag}-oracle", f"iso-{tag}-f952-A", iso_ora["resources"], iso_fA["resources"])
            iso_diff = sum(c["different_bytes"] for c in iso_ovf)
            isolation = {
                "dispatch": tag,
                "classification": "translation_in_dispatch" if iso_diff > 0 else "propagation_from_prefix",
                "f952_AA_diff_bytes": sum(c["different_bytes"] for c in iso_aa),
                "isolated_oracle_vs_f952_diff_bytes": iso_diff,
                "f952_AA": iso_aa,
                "oracle_vs_f952_isolated": iso_ovf,
            }
            print(f"ISOLATION {tag}: class={isolation['classification']} iso_diff={iso_diff} f952_AA_diff={isolation['f952_AA_diff_bytes']}", flush=True)
            break

    if first_divergent is None:
        print("ALL_D00_D11_MATCH_ORACLE -> running f952 A/A on final d11", flush=True)
        f952_d11_b = run_bank(out_root, "f952-d11-B", "d11", ["--external-f952-root", str(F952_ROOT)], expect_ext_count=12)
        f952_d11_a_rows = list(csv.DictReader((out_root / "f952-d11" / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
        aa_comps = compare_pair(out_root, "f952-d11", "f952-d11-B", f952_d11_a_rows, f952_d11_b["resources"])
        assert all(c["different_bytes"] == 0 for c in aa_comps), f"f952 d11 A/A diverged: {aa_comps}"
        d11_aa = {
            "f952_d11_B_seconds": f952_d11_b["seconds"],
            "f952_d11_B_spirv_validations": f952_d11_b["spirv_validations"],
            "vulkan_errors": 0,
            "total_different_bytes": 0,
            "comparisons": aa_comps,
        }
        print("F952_D11_AA_PASS 0_DIFFS", flush=True)

    # Verify all E2 packages untouched
    for i in range(12):
        tag = f"d{i:02d}"
        assert sha256_file(F952_ROOT / tag / f"{tag}_f952.spv") == pkg_shas_before[tag]["spv_sha256"]
        assert sha256_file(F952_ROOT / tag / f"{tag}_metadata.json") == pkg_shas_before[tag]["meta_sha256"]
    assert sha256_file(GCN_LIB) == EXPECTED_LIB_SHA
    assert sha256_file(BANK_ORIG) == EXPECTED_ORIG_SHA

    summary = {
        "identities": {
            "bank_f952_d00_exe_sha256": sha256_file(EXE),
            "gcn_recompiler_lib_sha256": lib_sha,
            "bank_control_exe_original_sha256": orig_sha,
            "e2_packages": pkg_shas_before,
        },
        "first_divergent_dispatch": first_divergent,
        "sweep": sweep_rows,
        "isolation": isolation,
        "d11_f952_aa": d11_aa,
    }
    (out_root / "d01-d11-sweep.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SWEEP_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
