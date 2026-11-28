#!/usr/bin/env python3
"""Reconcile complete local run67/69 captures; read-only, no device access.
Run: python3 tests/t67_assert/reconcile.py
Evidence (including chronology and exact file/line references) goes to out/.
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-"
CONFIG = [
    (67, "/home/icasula/e4-ftp-20261128/nro67-build-4abe23229653034e2f0bdc56129dd92e/d926166547d3e4f1491cb4f221583ae5", "/home/icasula/e2-t705-nro67-global-gate/out/t67/delivery.json", "a7bf8a98"),
    (69, "/home/icasula/e4-ftp-nro69-build-ab8640893557d2638a9562d1528b62f0/72be69f430240d7d1cd3dffbe3479e76", "/home/icasula/e2-t69-nro69-safe-recovery/out/t69/delivery.json", "d2597f95"),
]


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fields(s):
    return dict(re.findall(r"(\w+)=([^ ]+)", s))


def command(*a):
    return subprocess.check_output(a, text=True)


def audit(n, directory, receipt_path, commit):
    raw = Path(directory)
    receipt = json.loads(Path(receipt_path).read_text())
    build, run = receipt["build_id"], raw.name
    assert receipt["source_commit"].startswith(commit)
    logs = {p.name: p.read_text(errors="strict").splitlines() for p in raw.glob("*.log")}
    identity = "build=" + build + " run=" + run
    assert (raw / "session.partial").read_text().splitlines()[0] == "RUN_BEGIN " + identity
    assert logs["t8-fatal.log"][0] == "RUN_BEGIN " + identity
    for lines in logs.values():
        for line in lines:
            f = fields(line)
            if "build" in f:
                assert f["build"] == build and f["run"] == run
    if n == 67:
        manifest = json.loads((raw / "ftp-size-receipt.json").read_text())
        assert manifest["build"] == build and manifest["run"] == run
        for row in manifest["rows"]:
            assert (raw / row["file"]).stat().st_size == row["local_size"] == row["remote_size"]
    else:
        manifest = json.loads((raw / "manifest.sha256.json").read_text())
        assert manifest["build_id"] == build and manifest["run_id"] == run
        for row in manifest["files"]:
            f = raw / row["name"]
            assert f.stat().st_size == row["size"] and sha(f) == row["sha256"]
    for name, expected in receipt["symbol_artifacts"].items():
        f = Path(name)
        assert f.stat().st_size == expected["bytes"] and sha(f) == expected["sha256"]
    elf = next(k for k in receipt["symbol_artifacts"] if k.endswith(".elf"))
    nm = command(TOOLS + "nm", "-C", "-S", elf).splitlines()
    symbols = {}
    output = ROOT / "out/t67-69-reconcile"
    output.mkdir(parents=True, exist_ok=True)
    for symbol in ["VideoCore::UniqueImage::Create(vk::ImageCreateInfo const&)", "Vulkan::MasterSemaphore::Wait(unsigned long, unsigned long)", "assert_fail_impl()"]:
        row = next(l for l in nm if l.endswith(" T " + symbol))
        addr, size = [int(v, 16) for v in row.split()[:2]]
        symbols[symbol] = {"address": hex(addr), "size": size,
                           "addr2line": command(TOOLS + "addr2line", "-C", "-f", "-e", elf, hex(addr)).strip()}
        dis = command(TOOLS + "objdump", "-d", "-C", "--start-address=" + hex(addr), "--stop-address=" + hex(addr + size), elf)
        (output / (str(n) + "-" + symbol.split("::")[-1].split("(")[0] + ".disasm")).write_text(dis)
        if "MasterSemaphore" in symbol:
            assert "<t33_fatal>" in dis and "<assert_fail_impl()>" in dis
    def refs(name, predicate):
        return [{"file": str(raw / name), "line": i, "text": l} for i, l in enumerate(logs[name], 1) if predicate(l)]
    fatal = fields(next(l for l in logs["t8-fatal.log"] if l.startswith("T33_FATAL ")))
    dump = fields(next(l for l in logs["t8-fatal.log"] if l.startswith("T537_DUMP ")))
    submits = [fields(l) for l in logs["t8-fatal.log"] if l.startswith("T33_SUBMIT ")]
    allocs = [fields(l) for l in logs["t8-fatal.log"] if l.startswith("T537_ALLOC ")]
    total, atotal = int(fatal["submit_total"]), int(fatal["allocation_total"])
    assert dump["snapshot"] == "1"
    assert [int(r["seq"]) for r in submits] == list(range(total, total - 64, -1))
    assert [int(r["seq"]) for r in allocs] == list(range(atotal, max(0, atotal - 128), -1))
    assert int(dump["submit_omitted"]) == total - 64
    assert int(dump["allocation_omitted"]) == atotal - len(allocs)
    assert fatal["allocation_overwritten"] == "0" and atotal < 4096
    assert fields(next(l for l in logs["t8-fatal.log"] if l.startswith("T537_DUMP_END "))) == {"submit_latest": str(total), "allocation_latest": str(atotal)}
    samplers = refs("t8-telemetry.log", lambda l: "SAMPLER " in l and " T63 " in l)
    last = samplers[-1]
    t63 = fields(last["text"].split(" T63 ")[1])
    assert t63["req"] == "1" and t63["effective"] == "1" and t63["error"] == "0" and t63["timeout"] == "0"
    assert " final=0 " in last["text"]
    lost = [r for name in logs for r in refs(name, lambda l: bool(re.search(r"(?i)DeviceLost|DEVICE_LOST|Device lost|result\s*[=:]\s*-4\b|vkWaitSemaphores", l)))]
    denials = refs("t8-buffer.log", lambda l: "event=vkAllocateMemory " in l and "result=-2 " in l)
    for row in denials:
        f = fields(row["text"])
        assert f["admitted"] == "0" and int(f["size"]) > int(f["limit_bytes"]) - int(f["global_bytes"])
    chronology = []
    def add(kind, entries, clock):
        for r in entries:
            chronology.append({"kind": kind, "clock": clock, **r})
    add("startup error label; not a failing GPU submission", refs("t8-upstream.log", lambda l: "Failed to query layer properties: Success" in l), "upstream wall clock")
    add("capability/shader warning; not DeviceLost", refs("t8-upstream.log", lambda l: "[warn " in l), "upstream wall clock")
    add("first recorded allocation rejection; timestamp unavailable", denials[:1], "T196 sequence only; cannot assign an absolute timestamp")
    add("retained allocation history oldest first", list(reversed(refs("t8-fatal.log", lambda l: l.startswith("T537_ALLOC ")))), "ns from steady_clock; do not treat as a separate wall clock without calibration")
    add("last sampler before fatal; not final counters", [last], "sampler tick in milliseconds")
    add("latest submitted GPU work; does not prove completion", refs("t8-fatal.log", lambda l: l.startswith("T33_SUBMIT seq=" + str(total) + " ")), "tick_ms from system_clock")
    add("last recovery", refs("t8-buffer.log", lambda l: "event=oom_retry " in l)[-1:], "no timestamp; sequence/source control flow")
    add("first recorded fatal operation", refs("t8-fatal.log", lambda l: l.startswith("T33_FATAL ")), "no own timestamp; linked to assertion by exact source control flow")
    add("secondary assertion", refs("t8-upstream.log", lambda l: "[crit " in l), "upstream wall clock; ties do not order the two threads")
    add("session failure markers; not new VkResults", refs("t8-fatal.log", lambda l: l.startswith("FAILURE ")), "no timestamp; file order")
    if n == 67:
        assert not lost and fatal["operation"] == "upstream_assert"
        assert len(denials) > 0 and all(int(a["result"]) in [0, -2] for a in allocs)
        assert total == 32118 and atotal == 218 and int(t63["submit"]) == 32074
        retry = fields(refs("t8-buffer.log", lambda l: "event=oom_retry " in l)[-1]["text"])
        assert retry["wait"] == "0" and retry["retry"] == "-2" and retry["returned_to_driver"] == "0"
        assert "image.cpp:132" in logs["t8-upstream.log"][-2]
    else:
        assert fatal["operation"] == "vkWaitSemaphores" and fatal["result"] == "-4"
        assert not denials and all(a["result"] == "0" for a in allocs)
        assert total == 26325 and atotal == 16 and int(t63["submit"]) == 25665
        assert "vk_master_semaphore.cpp:74" in logs["t8-upstream.log"][-2]
    sources = {}
    for name in ["renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp", "renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_master_semaphore.cpp", "renderer/switch_videocore/diagnostics/t8_oom_diag.cpp"]:
        text = command("git", "-C", str(ROOT), "show", receipt["source_commit"] + ":" + name)
        sources[name] = {"sha256": hashlib.sha256(text.encode()).hexdigest(), "relevant_lines": [{"line": i, "text": l} for i,l in enumerate(text.splitlines(),1) if any(s in l for s in ["ASSERT_MSG", "t33_fatal(", "rows[512]", "allocations[4096]", "count<64", "acount<128", "T63::Result"]) ]}
    return {"nro": n, "raw": directory, "build": build, "run": run, "source_commit": receipt["source_commit"], "symbols": symbols, "symbol_receipt": receipt["symbol_artifacts"], "raw_sha256": {p.name: sha(p) for p in raw.iterdir() if p.is_file()}, "chronology_groups": chronology, "recorded_DeviceLost": lost, "denials": len(denials), "sources": sources, "bounds": {"fatal": fatal, "dump": dump, "last_T63": t63, "unsampled_submits": total - int(t63["submit"]), "submit_internal_capacity": 512, "allocation_internal_capacity": 4096, "no_final_T63": True, "channel_capture": "captured=0; cannot exclude unobserved faults", "symbol_limits": "Exact ELF/MAP hashes and named function disassembly, no captured assertion backtrace. ELF has no file/line DWARF; source lines come from logs and exact committed source.", "counter_limits": "Dump omissions are not overwrites. Only the latest 64 submits and 128 allocations are exported from 512/4096 slots. PROFILE api_fail is not evidence of a particular VkResult. Complete downloaded files do not imply lossless logging or a final snapshot.", "timestamp_limits": "T196/T33_FATAL/FAILURE have no timestamps. T537 allocation rows begin at seq91 for 67: first denial timestamp is not recoverable from retained ring."}}


def main():
    results = [audit(*c) for c in CONFIG]
    correction = "T752 attribution of vkWaitSemaphores=-4 to 67On/d9261665 is contradicted by all supplied raw files and internal identity. T716 correctly identifies the recorded terminal T514 image OOM in that run; do not generalize this into proof that no unobserved GPU fault occurred. 69On/72be69f4 records wait DeviceLost and secondary assertions, with zero allocation denials and all 16 allocation records successful. No evidence identifies the original GPU fault or establishes the gate as its cause."
    off = Path(CONFIG[0][1]).parent / "2dcfcf7b9d737e3a71840a7144d6775f/t8-fatal.log"
    off_lines = off.read_text().splitlines()
    off_fatal = next((i,l) for i,l in enumerate(off_lines,1) if l.startswith("T33_FATAL "))
    assert "operation=vkQueueSubmit result=-4 " in off_fatal[1]
    output = ROOT / "out/t67-69-reconcile/evidence.json"
    output.write_text(json.dumps({"status": "PASS", "correction": correction, "runs": results, "other_run_not_67On": {"file": str(off), "line": off_fatal[0], "text": off_fatal[1], "identity": off_lines[0]}}, indent=2) + "\n")
    print("PASS identities, complete captures, exact ELF/MAP hashes, symbols, chronology, ring limits")
    print(correction)
    print(output)


if __name__ == "__main__":
    main()
