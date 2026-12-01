#!/usr/bin/env python3
"""T1615 (ISA completa del 133): post-runner segment coverage, 131 differential proof,
standalone + linked lift_savedata.o audit, and isa-final.json publication.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

OUT_ROOT = Path("/mnt/v/masseffect/me1-sw2/out")
SRC = OUT_ROOT / "133-savedata-names-prepared"
OUT = OUT_ROOT / "133-savedata-names-isa"
SRC131 = OUT_ROOT / "131-work-prepared"
ISA131 = OUT_ROOT / "131-work-isa"
ELF = SRC / "133-savedata-names-ME1-nx2.elf"
NRO = SRC / "133-savedata-names-ME1.nro"
MAP = SRC / "133-savedata-names-ME1.map"
LIFT_SAVEDATA_O = Path("/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1/lift_savedata.o")

EXPECTED_COMMIT = "397a90ed6231fc7f7e61787ab247d828ce6d0403"
EXPECTED_NRO_SHA256 = "bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe"
EXPECTED_ELF_SHA256 = "3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6"
EXPECTED_BUILD_ID = "0a0188029f3b5ef2f4e10a360d589b1f"
EXPECTED_BASE_131_NRO_SHA256 = "307424f402f9c4bdcf4a4f23d83c9690286bbe8c6ca35d4539e92bea868f24c0"
EXPECTED_BASE_131_ELF_SHA256 = "5e52429bbf1127b63db9a63b1f35cd74961f90f0e314a737452b4e025a62a0e9"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def verify_candidate_manifest() -> tuple[str, dict[str, str]]:
    manifest_sha = sha(SRC / "SHA256SUMS")
    entries: dict[str, str] = {}
    for line in (SRC / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, rel = line.split(None, 1)
        p = SRC / rel.lstrip("*")
        assert sha(p) == expected, f"Candidate mismatch on {rel}"
        entries[rel] = expected
    return manifest_sha, entries


def verify_segments(result: dict) -> dict:
    b = ELF.read_bytes()
    phoff, shoff = struct.unpack_from("<QQ", b, 32)
    pe, pn, se, sn, si = struct.unpack_from("<HHHHH", b, 54)
    ph = [struct.unpack_from("<IIQQQQQQ", b, phoff + i * pe) for i in range(pn)]
    ss = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * se) for i in range(sn)]
    ns = ss[si]
    strings = b[ns[4] : ns[4] + ns[5]]
    name = lambda s: strings[s[0] : strings.index(0, s[0])].decode()

    assert not any(
        s[5] and name(s).startswith((".lift_safe_metadata", ".lift_bounded_tail", ".lift_bounded_native"))
        for s in ss
    )

    execs = []
    for p in ph:
        if p[0] != 1 or not (p[1] & 1):
            continue
        assert not (p[1] & 2) and p[2] % 4 == 0 and p[5] % 4 == 0
        sections = sorted(
            [s for s in ss if (s[2] & 4) and p[2] <= s[4] and s[4] + s[5] <= p[2] + p[5]],
            key=lambda s: s[4],
        )
        assert sections
        pos = p[2]
        gaps = []
        for s in sections:
            assert s[4] >= pos
            if s[4] > pos:
                gaps.append((pos, s[4]))
            pos = s[4] + s[5]
        if pos < p[2] + p[5]:
            gaps.append((pos, p[2] + p[5]))
        gap_bytes = 0
        for lo, hi in gaps:
            gap = b[lo:hi]
            assert lo % 4 == 0 and len(gap) % 4 == 0
            assert all(w[0] in (0, 0xD503201F) for w in struct.iter_unpack("<I", gap)), (
                "nonpadding executable gap",
                hex(lo),
                len(gap),
            )
            gap_bytes += len(gap)
        execs.append(
            {
                "address": hex(p[3]),
                "bytes": p[5],
                "words": p[5] // 4,
                "sections": [name(s) for s in sections],
                "section_words": sum(s[5] // 4 for s in sections),
                "padding_words": gap_bytes // 4,
                "padding_only_zero_or_A64_NOP": True,
            }
        )
    assert execs
    assert sum(x["section_words"] for x in execs) == result["coverage"]["raw_all_executable_words"]
    assert NRO.read_bytes()[0x40:0x50].hex() == result["build"] == EXPECTED_BUILD_ID
    seg = {
        "status": "PASS",
        "executable_segments": execs,
        "all_executable_segments_covered_by_audited_sections_and_padding": True,
        "metadata130_absent": True,
        "candidate_modified": False,
        "binding": {str(ELF): EXPECTED_ELF_SHA256, str(NRO): EXPECTED_NRO_SHA256},
        "physical_validation": False,
    }
    dump(OUT / "segment-coverage.json", seg)
    return seg


def verify_delta_131_vs_133(ident133: dict) -> dict:
    ident131 = json.loads((SRC131 / "identity-effective.json").read_text(encoding="utf-8"))
    res131 = json.loads((ISA131 / "result.json").read_text(encoding="utf-8"))

    assert res131["status"] == "PASS"
    assert res131["binding"]["nro_sha256"] == EXPECTED_BASE_131_NRO_SHA256
    assert res131["binding"]["elf_sha256"] == EXPECTED_BASE_131_ELF_SHA256
    assert ident133["base_nro_sha256"] == EXPECTED_BASE_131_NRO_SHA256
    assert ident133["base_commit"] == ident131["composition_commit"]
    assert ident131["corpus"] == ident133["corpus"]
    assert ident131["effective_archives"] == ident133["effective_archives"]
    assert ident131["configs"] == ident133["configs"]
    assert ident131["controls"] == ident133["controls"]
    assert ident131["cpu_commit"] == ident133["cpu_commit"]
    assert ident131["cpu_receipt_sha256"] == ident133["cpu_receipt_sha256"]

    rt131 = ident131["runtime"]
    rt133 = ident133["runtime"]
    assert set(rt131.keys()) == set(rt133.keys())
    changed_rt = {
        k: {"sha256_131": rt131[k], "sha256_133": rt133[k]}
        for k in sorted(rt131.keys())
        if rt131[k] != rt133[k]
    }
    assert list(changed_rt.keys()) == ["lift_savedata.o"]

    delta = {
        "reference_nro_id": "131",
        "reference_isa_result_path": "out/131-work-isa/result.json",
        "reference_isa_status": res131["status"],
        "reference_nro_sha256": EXPECTED_BASE_131_NRO_SHA256,
        "reference_elf_sha256": EXPECTED_BASE_131_ELF_SHA256,
        "reference_composition_commit": ident131["composition_commit"],
        "corpus_identical": True,
        "corpus_object_count": len(ident133["corpus"]),
        "effective_archives_identical": True,
        "effective_archive_count": len(ident133["effective_archives"]),
        "configs_identical": True,
        "controls_identical": True,
        "runtime_total_objects": len(rt133),
        "runtime_unchanged_objects": len(rt133) - len(changed_rt),
        "runtime_changed_objects": changed_rt,
        "policy_745_scope_selected": "FULL",
        "policy_745_reason": (
            "Decision #745 requires full ISA audit when corpus, runtime, or driver changes. "
            "In 133, runtime object lift_savedata.o changed (1 of 66 runtime objects); "
            "corpus (466 objects), driver/archives (14), configs, controls, and 65/66 runtime objects "
            "match approved 131 by SHA256. Both full final-ELF ISA audit and dedicated changed-object audit "
            "(standalone lift_savedata.o and linked .text range) were executed."
        ),
    }
    dump(OUT / "delta-131-vs-133.json", delta)
    return delta


def verify_changed_object(delta: dict) -> dict:
    expected_obj_sha = delta["runtime_changed_objects"]["lift_savedata.o"]["sha256_133"]
    assert LIFT_SAVEDATA_O.is_file(), f"Missing {LIFT_SAVEDATA_O}"
    obj_sha = sha(LIFT_SAVEDATA_O)
    assert obj_sha == expected_obj_sha, f"lift_savedata.o SHA mismatch: {obj_sha} != {expected_obj_sha}"

    obj_isa_path = OUT / "lift_savedata.o.isa.json"
    subprocess.run(
        ["python3", str(OUT / "audit.py"), str(LIFT_SAVEDATA_O), str(obj_isa_path)],
        check=True,
    )
    obj_isa = json.loads(obj_isa_path.read_text(encoding="utf-8"))
    assert not obj_isa["prohibited"], obj_isa["prohibited"]
    assert not obj_isa["observed_sme_sve"], obj_isa["observed_sme_sve"]

    # Also verify exact linked .text range of lift_savedata.o in final ELF via map
    pat = re.compile(r"^\s*\.text\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+lift_savedata\.o\s*$")
    matches = []
    with MAP.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line)
            if m:
                matches.append((int(m.group(1), 16), int(m.group(2), 16)))
    assert len(matches) == 1, matches
    sd_addr, sd_size = matches[0]
    sd_dis = subprocess.check_output(
        [
            "/usr/bin/llvm-objdump-19",
            "-d",
            f"--start-address={sd_addr}",
            f"--stop-address={sd_addr + sd_size}",
            str(ELF),
        ],
        text=True,
    )
    (OUT / "lift_savedata.dis").write_text(sd_dis, encoding="utf-8")
    dec_re = re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s")
    proh_re = re.compile(r"\bmrs\b.*\btpidr_el0\b|\b(?:axflag|xaflag)\b|\b(?:cntvct_el0|gcspr_el0|tpidr2_el0)\b")
    obs_re = re.compile(r"\b(?:smstop|addsvl|cntd)\b|\bstr\s+za\b")
    linked_decoded = 0
    for line in sd_dis.splitlines():
        if dec_re.match(line):
            linked_decoded += 1
            l = line.lower()
            assert not proh_re.search(l), line
            assert not obs_re.search(l), line
    assert linked_decoded == sd_size // 4

    binding = {
        "status": "PASS",
        "object": "lift_savedata.o",
        "object_sha256": obj_sha,
        "standalone_decoded_words": obj_isa["decoded_words"],
        "standalone_prohibited": len(obj_isa["prohibited"]),
        "standalone_observed_sme_sve": len(obj_isa["observed_sme_sve"]),
        "linked_text_address": hex(sd_addr),
        "linked_text_bytes": sd_size,
        "linked_text_decoded_words": linked_decoded,
        "linked_prohibited": 0,
        "linked_observed_sme_sve": 0,
    }
    dump(OUT / "changed-object-binding.json", binding)
    return binding


def main() -> None:
    manifest_sha_before, manifest_entries = verify_candidate_manifest()
    ident = json.loads((SRC / "identity-effective.json").read_text(encoding="utf-8"))
    result = json.loads((OUT / "result.json").read_text(encoding="utf-8"))
    assert result["status"] == "PASS"
    assert result["commit"] == EXPECTED_COMMIT
    assert result["build"] == EXPECTED_BUILD_ID
    assert result["binding"]["nro_sha256"] == EXPECTED_NRO_SHA256
    assert result["binding"]["elf_sha256"] == EXPECTED_ELF_SHA256
    assert result["binding"]["entire_conversion_equal"] is True
    assert result["unguarded_unwinder_cntd"] == 0
    assert result["isa_exception_active"] is False

    seg = verify_segments(result)
    delta = verify_delta_131_vs_133(ident)
    changed_obj = verify_changed_object(delta)

    final_doc = {
        "task": "T1615 (ISA completa del 133)",
        "origin_task": "T1601 (ISA del 133)",
        "verdict": "PASS",
        "status": "PASS",
        "scope": "FULL",
        "scope_policy": "#745",
        "candidate_dir": "out/133-savedata-names-prepared",
        "auxiliary_dir": "out/133-savedata-names-isa",
        "published_verdict_path": "out/133-savedata-names-prepared/isa-final.json",
        "composition_commit": EXPECTED_COMMIT,
        "build_id": EXPECTED_BUILD_ID,
        "hashes": {
            "nro_sha256": EXPECTED_NRO_SHA256,
            "elf_sha256": EXPECTED_ELF_SHA256,
            "map_sha256": manifest_entries["133-savedata-names-ME1.map"],
            "identity_effective_sha256": manifest_entries["identity-effective.json"],
            "candidate_sha256sums_sha256": manifest_sha_before,
            "auditor_sha256": result["auditor_sha256"],
            "accredited_auditor_sha256": result["accredited_auditor_sha256"],
            "base_131_nro_sha256": EXPECTED_BASE_131_NRO_SHA256,
            "base_131_elf_sha256": EXPECTED_BASE_131_ELF_SHA256,
            "changed_lift_savedata_o_sha256": changed_obj["object_sha256"],
            "unwinder_archive_sha256": result["unwinder"]["archive_sha256"],
            "unwinder_object_sha256": result["unwinder"]["object_sha256"],
        },
        "differential_vs_131": delta,
        "changed_object_audit": changed_obj,
        "binding": result["binding"],
        "coverage": result["coverage"],
        "segment_coverage": seg,
        "prohibited_count": 0,
        "unguarded_unwinder_cntd": result["unguarded_unwinder_cntd"],
        "isa_exception_active": result["isa_exception_active"],
        "remaining_conditional_observations": result["remaining_conditional_observations"],
        "guard": result["guard"],
        "guard_proofs": result["guard_proofs"],
        "unwinder": result["unwinder"],
        "input_manifest": {
            **result["input_manifest"],
            "note": "Only out/133-savedata-names-prepared/isa-final.json was added per T1601/T1615; all 31 candidate files and SHA256SUMS are unchanged.",
        },
        "candidate_modified": False,
        "candidate_recompiled": False,
        "physical_validation": False,
        "auditor_note_clarification": result["auditor_note_clarification"],
        "reproduce": "wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/runner.py <candidate133.json> && python3 scripts/t1601/finalize133.py",
    }

    final_path = SRC / "isa-final.json"
    dump(final_path, final_doc)

    # Re-verify all 31 candidate files and SHA256SUMS untouched after writing isa-final.json
    manifest_sha_after, _ = verify_candidate_manifest()
    assert manifest_sha_after == manifest_sha_before

    recipe_lines = [
        "V:/masseffect/me1-sw2/out/133-savedata-names-isa/RECIPE.txt",
        "T1615 (ISA completa del 133). Dictamen publicado en V:/masseffect/me1-sw2/out/133-savedata-names-prepared/isa-final.json.",
        f"Final NRO SHA256 {EXPECTED_NRO_SHA256}; ELF final SHA256 {EXPECTED_ELF_SHA256}; composition {EXPECTED_COMMIT}; build ID {EXPECTED_BUILD_ID}.",
        f"Alcance COMPLETO (#745): cambia 1/66 objetos runtime (lift_savedata.o SHA256 {changed_obj['object_sha256']}); corpus (466), archivos/driver (14), configs, controls y 65/66 runtime identicos por hash al 131 aprobado ({EXPECTED_BASE_131_NRO_SHA256}).",
        f"PASS: {result['coverage']['decoded_instruction_words']} palabras decodificadas, {result['coverage']['raw_all_executable_words']} barridas raw, 0 prohibidas, 20 observaciones SME/SVE solo en helpers con guarda readonly-zero, unwinder privado verificado, ELF->NRO identico byte a byte via elf2nro, lift_savedata.o ({changed_obj['standalone_decoded_words']} palabras) limpio.",
        "Reproducir con out/isa-candidate-runner/runner.py + scripts/t1601/candidate133.json + scripts/t1601/finalize133.py (sin recompilar ni modificar candidato).",
    ]
    (OUT / "RECIPE.txt").write_text("\n".join(recipe_lines) + "\n", encoding="utf-8")

    aux_files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (OUT / "SHA256SUMS").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in aux_files),
        encoding="utf-8",
    )

    print("PASS T1615 ISA 133 COMPLETE")
    print("isa-final.json SHA256:", sha(final_path))
    print("NRO SHA256:", EXPECTED_NRO_SHA256)
    print("ELF SHA256:", EXPECTED_ELF_SHA256)
    print("lift_savedata.o SHA256:", changed_obj["object_sha256"], "words:", changed_obj["standalone_decoded_words"])


if __name__ == "__main__":
    main()
