"""Host + AArch64/QEMU tests for T3907: F1 overlap false-trigger fix & main-thread wait breakdown."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/t3694"))
from analyze import analyze


def run(cmd, **kw):
    try:
        return subprocess.check_output(list(map(str, cmd)), stderr=subprocess.STDOUT, text=True, timeout=60, **kw)
    except subprocess.CalledProcessError as e:
        print(e.output)
        raise


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    src = ROOT / "runtime/switch/source"
    bare = ROOT / "runtime/bare"
    vc_hdr = ROOT / "renderer/switch_videocore/include"
    inc_flags = [
        f"-I{src}",
        f"-I{bare}",
        f"-I{ROOT / 'runtime/switch/savedata'}",
        f"-I{ROOT / 'runtime/switch/frozen_aux/codex-imports/final'}",
        f"-I{ROOT / 'runtime/switch/frozen_aux/pd3-gen'}",
        f"-I{ROOT / 'runtime/switch/frozen_aux/lift-gen'}",
        f"-I{ROOT / 'renderer/switch_videocore/diagnostics'}",
        f"-I{vc_hdr}",
    ]
    harness = ROOT / "scripts/t3907/test_f1_waits.c"

    # 1. Verify build scripts parse cleanly
    for f in [ROOT / "build/build_nro.py", ROOT / "build/noncorpus/configure.py"]:
        compile(f.read_text(encoding="utf-8-sig"), str(f), "exec")

    # 2. Verify syntax of all modified C units in both modes on native & aarch64
    units = [
        "lift_async_present.c",
        "lift_videoout.c",
        "lift_videocore_bridge.c",
        "lift_equeue.c",
        "sw_libc_shims125.c",
        "lift_profile_integration.c",
    ]
    for cc in ["gcc", "aarch64-linux-gnu-gcc"]:
        for mode in [0, 1]:
            for unit in units:
                run([
                    cc, "-Wall", "-Wextra", "-fsyntax-only", "-pthread",
                    "-DLIFT_VIDEOCORE", "-DLIFT_EXPERIMENT_ASYNC_PRESENT=1",
                    f"-DLIFT_DIAG_OVERLAP={mode}",
                    *inc_flags,
                    src / unit,
                ])

    results = {}
    with tempfile.TemporaryDirectory(prefix="t3907-") as tmp:
        t = Path(tmp)
        # QEMU user-mode traps EL0 cntpct_el0 reads in sw_libc_shims125.c; match scripts/t1987/test.py
        # on a temporary copy while keeping production sw_libc_shims125.c untouched on cntpct_el0.
        qemu_shim = t / "sw_libc_shims125_qemu.c"
        qemu_shim.write_text((src / "sw_libc_shims125.c").read_text().replace("cntpct_el0", "cntvct_el0"))

        for cc, runner, arch in [
            ("gcc", [], "native"),
            ("aarch64-linux-gnu-gcc", ["qemu-aarch64-static"], "qemu"),
        ]:
            shim_file = qemu_shim if arch == "qemu" else (src / "sw_libc_shims125.c")
            prod_units = [
                src / "lift_async_present.c",
                src / "lift_videoout.c",
                src / "lift_equeue.c",
                src / "lift_profile_integration.c",
                shim_file,
            ]
            common_flags = [
                cc, "-O2", "-std=gnu11", "-static", "-pthread",
                "-DME1_HOST_BENCH=1",
                "-DLIFT_VIDEOOUT_TEST=1",
                "-DME1_SERVICE_TEST=1",
                "-DLIFT_EXPERIMENT_ASYNC_PRESENT=1",
                *inc_flags,
            ]

            # OFF build & symbol check
            off_exe = t / f"{arch}-off"
            run(common_flags + ["-DLIFT_DIAG_OVERLAP=0", harness] + prod_units + ["-o", off_exe])
            off_out = run(runner + [off_exe])
            assert "OFF_PASS" in off_out, off_out
            nm_out = run(["nm", off_exe])
            for forbidden in ["overlap_rows", "g_main_waits", "lift_main_waits_enter"]:
                assert forbidden not in nm_out, f"OFF binary leaked symbol {forbidden}"

            # ON build + zero-heap wrapper check + Part 1 & Part 2 execution
            on_exe = t / f"{arch}-on"
            trace_dir = args.out / arch
            trace_dir.mkdir(parents=True, exist_ok=True)
            run(
                common_flags + [
                    "-DLIFT_DIAG_OVERLAP=1",
                    "-DWRAP_HEAP_CHECK=1",
                    "-Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc",
                    harness,
                ] + prod_units + ["-o", on_exe]
            )
            on_out = run(runner + [on_exe, str(trace_dir)])
            assert "PART1_PASS" in on_out and "PART2_PASS" in on_out, on_out
            deps_out = run(runner + [on_exe, str(trace_dir), "deps"])
            assert "PART1_DEPS_PASS" in deps_out, deps_out

            # Analyze overlap JSONL traces from Part 1
            r1a = analyze(trace_dir / "part1_1a.jsonl")
            assert r1a["complete"], r1a
            assert len(r1a["samples"]) >= 1, r1a
            s0 = r1a["samples"][0]
            assert s0["first_dependency_kind"] == 13, f"expected OV_GATE_BEGIN=13 on clean flip gap, got {s0}"
            assert not any(w["kind"] in (11, 20) for w in s0["waits"]), f"unexpected false VO/DRAIN wait: {s0}"

            r1_deps = analyze(trace_dir / "part1_deps.jsonl")
            assert r1_deps["complete"], r1_deps
            kinds = [s["first_dependency_kind"] for s in r1_deps["samples"]]
            # Expect: [13 (tail flip 2), 18 (1b label_pending=1), 20 (1c WaitVblank), 11 (1d Drain busy), 20 (1e WaitEqueue block)]
            assert kinds[-4:] == [18, 20, 11, 20], f"unexpected dependency sequence: {kinds}"

            results[arch] = {
                "off_no_symbols_no_mw_fields": True,
                "zero_heap_hotpath": True,
                "part1_1a_first_dep": s0["first_dependency_kind"],
                "part1_deps_sequence": kinds[-4:],
                "log": on_out.strip(),
            }

    (args.out / "tests.json").write_text(json.dumps(results, indent=2) + "\n")
    print("PASS native/QEMU OFF, 0-heap, F1 non-blocking VO fix, and main-thread waits accounting")


if __name__ == "__main__":
    main()
