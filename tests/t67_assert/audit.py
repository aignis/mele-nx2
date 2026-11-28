#!/usr/bin/env python3
"""Read-only, repeatable run67 On assertion audit; no runtime changes."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

BUILD = "4abe23229653034e2f0bdc56129dd92e"
RUN = "d926166547d3e4f1491cb4f221583ae5"
COMMIT = "a7bf8a9851cee2fe3b5bff1490f28a83156883d0"
DEFAULT = Path("/home/icasula/e4-ftp-20261128") / ("nro67-build-" + BUILD) / RUN
RECEIPT = Path("/home/icasula/e2-t705-nro67-global-gate/out/t67/delivery.json")
TOOLS = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-"
ROOT = Path(__file__).resolve().parents[2]


def fields(line):
    return dict(re.findall(r"([A-Za-z0-9_]+)=([^ ]+)", line))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(*args):
    return subprocess.check_output(args, text=True)


def main():
    ap = argparse.ArgumentParser(__doc__)
    ap.add_argument("--raw", type=Path, default=DEFAULT)
    ap.add_argument("--receipt", type=Path, default=RECEIPT)
    ap.add_argument("--output", type=Path, default=ROOT / "out/t67-assert/evidence.json")
    args = ap.parse_args()
    receipt = json.loads(args.receipt.read_text())
    assert receipt["source_commit"] == COMMIT and receipt["build_id"] == BUILD
    symbols = []
    for name, expected in receipt["symbol_artifacts"].items():
        path = Path(name)
        actual = {"path": name, "bytes": path.stat().st_size, "sha256": sha(path)}
        assert actual["sha256"] == expected["sha256"] and actual["bytes"] == expected["bytes"]
        symbols.append(actual)
    elf = next(Path(s["path"]) for s in symbols if s["path"].endswith(".elf"))
    raw = {p.name: p.read_text(errors="replace").splitlines()
           for p in args.raw.iterdir() if p.suffix == ".log"}
    ftp = json.loads((args.raw / "ftp-size-receipt.json").read_text())
    assert ftp["build"] == BUILD and ftp["run"] == RUN
    for row in ftp["rows"]:
        assert (args.raw / row["file"]).stat().st_size == row["local_size"] == row["remote_size"]
    assert any("build=" + BUILD + " run=" + RUN in l for l in raw["t8-fatal.log"])
    upstream = raw["t8-upstream.log"]
    assert "image.cpp:132 Create: Assertion Failed!" in upstream[-2]
    assert upstream[-1] == "Failed allocating image with error ErrorOutOfDeviceMemory"
    assert not any(re.search(r"DeviceLost|DEVICE_LOST|result=-4(?: |$)", l)
                   for ls in raw.values() for l in ls)
    fatal = raw["t8-fatal.log"]
    dump = fields(next(l for l in fatal if l.startswith("T537_DUMP ")))
    assert dump["snapshot"] == "1"
    submits = [fields(l) for l in fatal if l.startswith("T33_SUBMIT ")]
    allocs = [fields(l) for l in fatal if l.startswith("T537_ALLOC ")]
    assert [int(r["seq"]) for r in submits] == list(range(32118, 32054, -1))
    assert [int(r["seq"]) for r in allocs] == list(range(218, 90, -1))
    assert any(l.startswith("T537_DUMP_END ") for l in fatal)
    assert dump["submit_omitted"] == "32054" and dump["allocation_omitted"] == "90"
    assert fields(next(l for l in fatal if l.startswith("T33_FATAL ")))["allocation_overwritten"] == "0"
    rows = [fields(l) for l in raw["t8-buffer.log"] if "event=vkAllocateMemory " in l]
    denied = rows[-12:]
    assert len(denied) == 12
    for r in denied:
        assert r["admitted"] == "0" and r["result"] == "-2"
        assert int(r["global_bytes"]) == 2337636352 and int(r["limit_bytes"]) == 2361393152
        assert int(r["size"]) > int(r["limit_bytes"]) - int(r["global_bytes"])
    retry = fields(raw["t8-buffer.log"][-1])
    for k, v in {"event": "oom_retry", "first": "-2", "retry": "-2", "wait": "0",
                 "target_tick": "32118", "known_gpu_after": "32118", "suballocations_freed": "64",
                 "returned_to_driver": "0", "blocks_before": "38", "blocks_after": "38"}.items():
        assert retry[k] == v
    stage = [fields(l) for l in raw["t272-stages.log"]]
    assert stage[-1]["stage"] == "m1_exit" and stage[-1]["result"] == "-2"
    nm = run(TOOLS + "nm", "-C", str(elf)).splitlines()
    wanted = ["VideoCore::UniqueImage::Create(vk::ImageCreateInfo const&)",
              "assert_fail_impl()", "t272_mark", "vmaCreateImage"]
    symbol_lines = {name: next(l for l in nm if l.endswith(" T " + name)) for name in wanted}
    assert int(symbol_lines[wanted[0]].split()[0], 16) == 0xa17e380
    anchor = int(symbol_lines["t272_mark"].split()[0], 16)
    assert anchor == 0xa0c8ac0
    bases = {int(r["anchor_pc"], 16) - anchor for r in stage if "anchor_pc" in r}
    assert bases == {0x8000000}
    pc_symbols = {}
    for pc in sorted({int(r["caller_pc"], 16) for r in stage if int(r.get("caller_pc", "0"), 16)}):
        pc_symbols[hex(pc)] = {"elf_pc": hex(pc - 0x8000000),
                              "symbol": run(TOOLS + "addr2line", "-C", "-f", "-i", "-e", str(elf), hex(pc - 0x8000000)).strip()}
    disasm = run(TOOLS + "objdump", "-d", "-C", "--start-address=0xa17e380",
                 "--stop-address=0xa17f520", str(elf))
    calls = [l for l in disasm.splitlines() if any(s in l for s in
             ["<vmaCreateImage>", "<assert_fail_impl()>", "<Vulkan::MasterSemaphore::Wait",
              "<Vulkan::Scheduler::Flush", "<T249::t249_record"])]
    assert sum("<vmaCreateImage>" in l for l in calls) == 2
    source_names = ["renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp",
                    "renderer/switch_videocore/diagnostics/t249_oom_retry.h",
                    "renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp",
                    "renderer/switch_videocore/diagnostics/t514_budget.h",
                    "renderer/switch_videocore/diagnostics/t8_oom_diag.cpp",
                    "renderer/switch_videocore/platform.cpp"]
    for name in source_names:
        original = subprocess.check_output(["git", "-C", str(ROOT), "show", COMMIT + ":" + name])
        assert hashlib.sha256(original).hexdigest() == sha(ROOT / name)
    image = (ROOT / source_names[0]).read_text().splitlines()
    assert 'ASSERT_MSG(result == VK_SUCCESS' in image[131]
    assert 'Allocation allocations[4096]' in (ROOT / source_names[4]).read_text()
    snapshots = []
    for line in raw["t8-telemetry.log"]:
        if "SAMPLER " not in line or " T63 " not in line:
            continue
        prefix, counters = line.split(" T63 ", 1)
        meta = re.search(r"tick=([0-9]+) SAMPLER seq=([0-9]+)", prefix)
        # Keep sampler clock separate from the T63 GPU tick.
        snapshots.append({"ms": int(meta[1]), "seq": int(meta[2]), **fields(counters)})
    deltas = []
    for a, b in zip(snapshots, snapshots[1:]):
        d = {"from": a["seq"], "to": b["seq"], "ms": b["ms"] - a["ms"]}
        for k in ["submit", "eligible", "wait", "returned", "attempts", "ok", "timeout", "error"]:
            d[k] = int(b[k]) - int(a[k])
        deltas.append(d)
    last = snapshots[-1]
    assert last["submit"] == "32074" and last["ok"] == "30817"
    assert all(r["timeout"] == "0" and r["error"] == "0" for r in snapshots)
    off_dir = args.raw.parent / "2dcfcf7b9d737e3a71840a7144d6775f"
    off = {}
    if off_dir.exists():
        off_fatal = (off_dir / "t8-fatal.log").read_text().splitlines()
        off["fatal"] = next(l for l in off_fatal if l.startswith("T33_FATAL "))
        assert "operation=vkQueueSubmit result=-4 " in off["fatal"]
        off["last_T63"] = fields([l for l in (off_dir / "t8-telemetry.log").read_text().splitlines()
                                  if "SAMPLER" in l and " T63 " in l][-1].split(" T63 ", 1)[1])
        assert off["last_T63"]["wait"] == "0" and off["last_T63"]["req"] == "0"
        off["raw_hashes"] = {n: sha(off_dir / n) for n in ["t8-fatal.log", "t8-telemetry.log"]}
    result = {
        "status": "PASS", "build": BUILD, "run": RUN, "source_commit": COMMIT,
        "receipt": {"path": str(args.receipt), "sha256": sha(args.receipt)},
        "symbols_verified": symbols, "elf_symbols": symbol_lines, "relocation": "0x8000000",
        "T272_caller_symbols": pc_symbols, "static_calls_not_captured_assert_stack": calls,
        "upstream_assertion": upstream[-2:],
        "cause": "T514 global 2252 MiB admission cap rejects VMA image block growth before driver; T249 retry also fails; image.cpp:132 aborts.",
        "primary_error": "VK_ERROR_OUT_OF_DEVICE_MEMORY (-2), generated by admission wrapper; not a recorded VK_ERROR_DEVICE_LOST (-4).",
        "last_allocation_denials": denied, "last_recovery": retry,
        "last_T272": stage[-12:], "T63_snapshots": snapshots, "Off_contrast": off, "T63_deltas": deltas,
        "ring": {"dump": dump, "submit_range": [32055, 32118], "allocation_range": [91, 218],
                 "submit_internal_capacity": 512, "T63_internal_rows": 64, "T63_sampler_exports": "latest row only; no complete 64-row dump", "allocation_internal_capacity": 4096,
                 "submit_span_ms": int(submits[0]["tick_ms"]) - int(submits[-1]["tick_ms"]),
                 "allocation_span_ns": int(allocs[0]["ns"]) - int(allocs[-1]["ns"]),
                 "T63_last_to_fatal_submits": 32118 - int(last["submit"]),
                 "allocation_overwritten": 0,
                 "note": "Output caps 64/128 omit older retained rows; allocation_omitted=90 does not imply overwrite. Submit omissions include both earlier history and ring overwrites."},
        "limits": ["ELF has function symbols but addr2line lacks file/line debug data; image.cpp:132 comes from upstream log and exact checked source.",
                   "No captured assertion backtrace or image descriptor: parent caller, guest address, dimensions and format cannot be accredited.",
                   "No final T63 snapshot: 44 final submits beyond sampler are not a per-submit gate trace. T272 proves final recovery wait success.",
                   "Channel capture=0: absence of recorded DeviceLost does not establish absence of any unobserved hardware fault.",
                   "OOM log is buffer-specific and empty here; image failure is preserved by upstream/T196/T272.",
                   "No causal On/Off allocation comparison in identical scene; do not attribute cap exhaustion to the gate."],
        "source_hashes": {n: sha(ROOT / n) for n in source_names},
        "raw_hashes": {p.name: sha(p) for p in args.raw.iterdir() if p.is_file()}
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + chr(10))
    (args.output.parent / "create-disassembly.txt").write_text(disasm)
    print("PASS exact symbols, source, allocation cap, recovery, T63 intervals and ring bounds")
    print(args.output)


if __name__ == "__main__":
    main()
