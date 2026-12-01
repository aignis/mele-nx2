#!/usr/bin/env python3
"""
T1730: Update compose-stack.json and compose-corpus.json with objects_ready=true
and exact hashes of transform-receipts, verify-result, qemu-tests, and concurrency-litmus,
keeping ready=false / nro_ready=false separated from final NRO gates.
"""
import datetime
import hashlib
import json
from pathlib import Path

OUT_BASE = Path("/mnt/v/masseffect/me1-sw2/out/barriers133")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

for variant, cfile in [("stack", "compose-stack.json"), ("corpus", "compose-corpus.json")]:
    cp = OUT_BASE / cfile
    vdir = OUT_BASE / variant
    data = json.loads(cp.read_text())
    ver = json.loads((vdir / "verify-result.json").read_text())
    rec = json.loads((vdir / "transform-receipts.json").read_text())
    qem = json.loads((vdir / "qemu-tests.json").read_text())
    con = json.loads((vdir / "concurrency-litmus.json").read_text())

    assert ver["status"] == "PASS" and ver["unauthorized_byte_diffs"] == 0
    assert qem["stats"]["functional_cases_failed"] == 0 and qem["stats"]["mutant_detected"] == 1

    data["updated_utc"] = now_utc
    data["objects_ready"] = True
    data["nro_ready"] = False
    data["ready"] = False
    data["status"] = "OBJECTS_READY_TRUE_NRO_GATES_PENDING"
    data["object_package"] = {
        "task": "T1730 (Objetos experimentales DMB del 133)",
        "objects_dir": f"out/barriers133/{variant}/objects",
        "transformed_objects_count": rec["transformed_objects_count"],
        "unchanged_corpus_objects_count": rec["unchanged_corpus_objects_count"],
        "total_patched_instructions": rec["total_patched_instructions"],
        "old_opcode_totals": rec["old_opcode_totals"],
        "new_opcode": rec["new_opcode"],
        "receipt_kind": rec["receipt_kind"],
        "global_provenance_pass": False,
        "transform_receipts_path": f"out/barriers133/{variant}/transform-receipts.json",
        "transform_receipts_sha256": sha256_file(vdir / "transform-receipts.json"),
        "offsets_manifest_path": f"out/barriers133/{variant}/offsets.tsv.gz",
        "offsets_manifest_sha256": sha256_file(vdir / "offsets.tsv.gz"),
        "independent_verify_path": f"out/barriers133/{variant}/verify-result.json",
        "independent_verify_sha256": sha256_file(vdir / "verify-result.json"),
        "independent_verify_status": ver["status"],
        "qemu_tests_path": f"out/barriers133/{variant}/qemu-tests.json",
        "qemu_tests_sha256": sha256_file(vdir / "qemu-tests.json"),
        "qemu_tests_status": qem["status"],
        "concurrency_litmus_path": f"out/barriers133/{variant}/concurrency-litmus.json",
        "concurrency_litmus_sha256": sha256_file(vdir / "concurrency-litmus.json"),
        "concurrency_litmus_verdict": con["gate_verdict"],
    }
    cp.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Updated {cp} (objects_ready=True, nro_ready=False, SHA256 {sha256_file(cp)})")
