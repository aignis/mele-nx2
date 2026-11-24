from pathlib import Path
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent
BANK_REF = Path(r"V:\masseffect\me1-sw2\out\e3-windows-bank-20261124-0645")
GCN_LIB = Path(r"C:\Users\halco\e2-gcn-windows-20261124\build\gcn_recompiler.lib")
CAPTURE = BANK_REF / "generic-flip_001.me1cap"
BANK_ORIG = BANK_REF / "bank_control.exe"
F952_ROOT = Path(r"C:\Users\halco\e2-f952-bink-20261124")
REF_SWEEP = ROOT / "d01-d11-sweep"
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


def main() -> None:
    lib_sha = sha256_file(GCN_LIB)
    orig_sha = sha256_file(BANK_ORIG)
    assert lib_sha == EXPECTED_LIB_SHA
    assert orig_sha == EXPECTED_ORIG_SHA

    tr = subprocess.run([str(TEST_EXE)], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert tr.returncode == 0 and "ALL_F952_LOADER_TESTS_PASS (17/17)" in tr.stdout
    print("UNIT_TESTS_PASS 17/17", flush=True)

    out_root = ROOT / "native-r8-sweep"
    out_root.mkdir(exist_ok=True)

    rows_summary = []
    total_vuids = 0
    total_diffs = 0
    caps_line = None

    for i in range(12):
        tag = f"d{i:02d}"
        d = out_root / f"native-r8-{tag}"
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
        cmd = [str(EXE), str(CAPTURE), "--stop-after", tag, "--external-f952-root", str(F952_ROOT), "--native-r8-views"]
        t = time.monotonic()
        r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=120)
        elapsed = time.monotonic() - t
        (d / "stdout.log").write_text(r.stdout, encoding="utf-8")
        (d / "stderr.log").write_text(r.stderr, encoding="utf-8")
        log = r.stdout + "\n" + r.stderr
        assert r.returncode == 0 and "E3_COMPLETE" in log and "views=native-r8" in log, (
            f"{tag} failed rc={r.returncode}\n{r.stderr}"
        )
        if caps_line is None:
            for l in r.stdout.splitlines():
                if l.startswith("E3_NATIVE_R8_CAPS"):
                    caps_line = l
                    print(caps_line, flush=True)
        vuid_matches = re.findall(r"\[\s*(VUID-[^\]]+)\s*\]", log)
        val_errors = log.count("Validation Error:")
        total_vuids += len(vuid_matches)
        vals = sorted(d.glob("val-d*.log"))
        ext_vals = sorted(d.glob("val-external-*.log"))
        assert len(vals) == 12 and all(v.stat().st_size == 0 for v in vals)
        assert len(ext_vals) == i + 1 and all(v.stat().st_size == 0 for v in ext_vals)

        ref_dir = REF_SWEEP / f"f952-{tag}"
        ref_rows = list(csv.DictReader((ref_dir / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
        nat_rows = list(csv.DictReader((d / "resources.tsv").open(encoding="utf-8"), delimiter="\t"))
        assert len(ref_rows) == len(nat_rows)
        comps = []
        d_diff = 0
        for rr, nr in zip(ref_rows, nat_rows):
            assert rr["file"] == nr["file"] and rr["bytes"] == nr["bytes"] and rr["kind"] == nr["kind"]
            xr = (ref_dir / rr["file"]).read_bytes()
            xn = (d / nr["file"]).read_bytes()
            assert hashlib.sha256(xn).hexdigest() == nr["sha256"]
            if xr == xn:
                diff_bytes = 0
                first_off = None
                first_texel = None
            else:
                diff_bytes = sum(a != b for a, b in zip(xr, xn))
                first_off = next(idx for idx, (a, b) in enumerate(zip(xr, xn)) if a != b)
                w = int(nr["width"])
                ch = int(nr["channels"]) if int(nr["channels"]) > 0 else 1
                first_texel = None
                if nr["kind"] == "plane" and w > 0:
                    px = first_off // ch
                    first_texel = {"x": px % w, "y": px // w, "channel": first_off % ch, "ref_u8": xr[first_off], "native_u8": xn[first_off]}
                elif nr["kind"] == "plane32" and w > 0:
                    el = first_off // 4
                    px = el // ch
                    first_texel = {
                        "x": px % w, "y": px // w, "channel": el % ch,
                        "ref_u32": int.from_bytes(xr[el * 4 : el * 4 + 4], "little"),
                        "native_u32": int.from_bytes(xn[el * 4 : el * 4 + 4], "little"),
                    }
            d_diff += diff_bytes
            comps.append({
                "kind": nr["kind"],
                "file": nr["file"],
                "bytes": int(nr["bytes"]),
                "width": int(nr["width"]),
                "height": int(nr["height"]),
                "pitch": int(nr["pitch"]),
                "channels": int(nr["channels"]),
                "sha256_widened_63267d1f": rr["sha256"],
                "sha256_native_r8": nr["sha256"],
                "different_bytes": diff_bytes,
                "first_difference_offset": first_off,
                "first_texel": first_texel,
            })
        total_diffs += d_diff
        rows_summary.append({
            "dispatch": tag,
            "seconds": round(elapsed, 3),
            "spirv_validations": len(vals) + len(ext_vals),
            "validation_errors": val_errors,
            "vuids": vuid_matches,
            "total_different_bytes": d_diff,
            "comparisons": comps,
        })
        print(f"NATIVE_R8 {tag}: resources={len(comps)} diff_bytes={d_diff} val_errors={val_errors} vuids={vuid_matches} {elapsed:.2f}s", flush=True)

    summary = {
        "identities": {
            "bank_f952_d00_exe_sha256": sha256_file(EXE),
            "gcn_recompiler_lib_sha256": lib_sha,
            "bank_control_exe_original_sha256": orig_sha,
        },
        "native_r8_caps": caps_line,
        "total_validation_errors": sum(r["validation_errors"] for r in rows_summary),
        "total_vuids": total_vuids,
        "total_different_bytes": total_diffs,
        "dispatches": rows_summary,
    }
    (out_root / "native-r8-sweep.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"NATIVE_R8_SWEEP_COMPLETE total_diffs={total_diffs} total_val_errors={summary['total_validation_errors']}", flush=True)


if __name__ == "__main__":
    main()
