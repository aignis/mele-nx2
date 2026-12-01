#!/usr/bin/env python3
"""T1641 (ISA completa del perfil 128b sobre 133): reuses accredited audit.py
(SHA256 0c40c3f9...) with full #745 scope, verifies 133 differential hashes,
changed runtime objects, profiler archive members, unwinder, readonly-zero SME
guards, segment coverage, and byte-exact elf2nro conversion.

Never recompiles or modifies any candidate artifact; publishes final verdict to
out/128b-on133-driver-profile-prepared/isa-final.json and auxiliary evidence to
out/128b-on133-driver-profile-isa/.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

OUT_ROOT = Path("/mnt/v/masseffect/me1-sw2/out")
SRC = OUT_ROOT / "128b-on133-driver-profile-prepared"
OUT = OUT_ROOT / "128b-on133-driver-profile-isa"
TMP = Path("/mnt/v/masseffect/build/t1641-isa128b")
BASE_133 = OUT_ROOT / "133-savedata-names-prepared"
UW = OUT_ROOT / "t1417-unwinder-nosve"
AUDITOR_SRC = OUT_ROOT / "isa-candidate-runner/templates/audit.py"

EXPECTED_AUDITOR_SHA256 = "0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c"
EXPECTED_NRO_SHA256 = "06ae08c48663b9f838ce5d4237e947a9a15e32a0cf3ed6d97a1f71e94c8bea8f"
EXPECTED_ELF_SHA256 = "dfeebb2f8bbf3a84e9e6761b2c46977a90fe43d5adf0f0bf10802e1c5f8e1e70"
EXPECTED_BUILD_ID = "33be16f019aae85e1aeb884a8c1b3127"
EXPECTED_BASE_133_NRO_SHA256 = "bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe"
EXPECTED_BASE_133_ELF_SHA256 = "3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6"

ELF = SRC / "128b-driver-profile-on133-ME1-nx2.elf"
NRO = SRC / "128b-driver-profile-on133-ME1.nro"
MAP = SRC / "128b-driver-profile-on133-ME1.map"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def verify_candidate_manifest() -> tuple[str, str, dict[str, str]]:
    manifest_sha = sha(SRC / "SHA256SUMS")
    verif_sha = sha(SRC / "verification.json")
    entries: dict[str, str] = {}
    for line in (SRC / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, rel = line.split(None, 1)
        assert sha(SRC / rel.lstrip("*")) == expected, f"Candidate mismatch: {rel}"
        entries[rel] = expected
    return manifest_sha, verif_sha, entries


def verify_differential_vs_133(ident: dict, delta_doc: dict) -> dict:
    ident133 = json.loads((BASE_133 / "identity-effective.json").read_text(encoding="utf-8"))
    isa133 = json.loads((BASE_133 / "isa-final.json").read_text(encoding="utf-8"))
    assert isa133["status"] == "PASS"
    assert isa133["hashes"]["nro_sha256"] == EXPECTED_BASE_133_NRO_SHA256
    assert isa133["hashes"]["elf_sha256"] == EXPECTED_BASE_133_ELF_SHA256
    assert ident["base_nro"]["sha256"] == EXPECTED_BASE_133_NRO_SHA256
    assert ident["base_elf"]["sha256"] == EXPECTED_BASE_133_ELF_SHA256

    # Compare corpus (normalize path keys to basenames or relative)
    c133 = {Path(k).name: v for k, v in ident133["corpus"].items()}
    c_new = {Path(k).name: v for k, v in ident["corpus_hashes"].items()}
    assert len(c133) == len(c_new) == 466
    assert c133 == c_new, "Corpus mismatch vs 133"

    # Compare runtime objects
    rt133 = ident133["runtime"]
    rt_new = ident["runtime"]
    assert set(rt133.keys()) == set(rt_new.keys())
    changed_rt = {
        k: {"sha256_133": rt133[k], "sha256_128b_on133": rt_new[k]}
        for k in sorted(rt133.keys())
        if rt133[k] != rt_new[k]
    }
    expected_rt_changed = {"lift_dispatch.o", "lift_overlay.o", "lift_perf.o", "lift_threads.o"}
    assert set(changed_rt.keys()) == expected_rt_changed, f"Unexpected runtime delta: {sorted(changed_rt)}"

    # Compare effective archives (normalize by basename, distinguishing unwinder libgcc.a)
    def norm_arch(k: str) -> str:
        if "t1417-unwinder-nosve" in k:
            return "t1417-unwinder-nosve/libgcc.a"
        return Path(k).name

    a133 = {norm_arch(k): v for k, v in ident133["effective_archives"].items()}
    a_new = {norm_arch(k): v for k, v in ident["effective_archives"].items()}
    assert set(a133.keys()) == set(a_new.keys())
    changed_arch = {
        k: {"sha256_133": a133[k], "sha256_128b_on133": a_new[k]}
        for k in sorted(a133.keys())
        if a133[k] != a_new[k]
    }
    assert list(changed_arch.keys()) == ["libguest_profiler_switch.a"], f"Unexpected archive delta: {changed_arch}"

    diff_summary = {
        "reference_nro_id": "133",
        "reference_isa_path": "out/133-savedata-names-prepared/isa-final.json",
        "reference_isa_status": isa133["status"],
        "reference_nro_sha256": EXPECTED_BASE_133_NRO_SHA256,
        "reference_elf_sha256": EXPECTED_BASE_133_ELF_SHA256,
        "reference_composition_commit": ident133["composition_commit"],
        "corpus_identical": True,
        "corpus_object_count": len(c_new),
        "runtime_total_objects": len(rt_new),
        "runtime_unchanged_objects": len(rt_new) - len(changed_rt),
        "runtime_changed_objects": changed_rt,
        "effective_archives_total": len(a_new),
        "effective_archives_unchanged": len(a_new) - len(changed_arch),
        "effective_archives_changed": changed_arch,
        "driver_libouncevk_unchanged": a_new["libouncevk.a"] == a133["libouncevk.a"],
        "renderer_videocore_unchanged": a_new["libshadps4_videocore_sw2.a"] == a133["libshadps4_videocore_sw2.a"],
        "unwinder_libgcc_unchanged": a_new["t1417-unwinder-nosve/libgcc.a"] == a133["t1417-unwinder-nosve/libgcc.a"],
        "savedata_133_unchanged": rt_new["lift_savedata.o"] == rt133["lift_savedata.o"],
        "policy_745_scope_selected": "FULL",
        "policy_745_reason": (
            "Decision #745 requires full ISA audit when corpus, runtime, or driver changes. "
            "In 128b-on-133, 4 of 66 runtime objects (lift_dispatch.o, lift_overlay.o, lift_perf.o, lift_threads.o) "
            "and T1214_PROFILER_LIB (libguest_profiler_switch.a) changed relative to approved 133; "
            "466/466 corpus objects, 62/66 runtime objects (including lift_savedata.o), and 13/14 archives "
            "(driver, renderer, unwinder) match approved 133 by SHA256. Full final-ELF ISA audit plus dedicated "
            "changed-object and profiler-archive member audits were executed."
        ),
    }
    dump(OUT / "delta-133-vs-128b-on133.json", diff_summary)
    return diff_summary


def audit_changed_objects_and_profiler(audit_py: Path, delta_doc: dict) -> dict:
    rt_results = {}
    for name, meta in sorted(delta_doc["runtime_objects_replaced"].items()):
        obj_path = Path("/mnt/v/masseffect/me1-sw2") / meta["to_128_on_path"]
        assert obj_path.is_file() and sha(obj_path) == meta["to_128_on_sha256"], name
        out_isa = OUT / f"{name}.isa.json"
        subprocess.run(["python3", str(audit_py), str(obj_path), str(out_isa)], check=True)
        res = json.loads(out_isa.read_text(encoding="utf-8"))
        assert not res["prohibited"], (name, res["prohibited"])
        assert not res["observed_sme_sve"], (name, res["observed_sme_sve"])
        rt_results[name] = {
            "path": meta["to_128_on_path"],
            "sha256": meta["to_128_on_sha256"],
            "decoded_words": res["decoded_words"],
            "prohibited": 0,
            "observed_sme_sve": 0,
        }

    prof_meta = delta_doc["archive_replaced"]
    prof_path = Path("/mnt/v/masseffect/me1-sw2") / prof_meta["to_128b_path"]
    assert prof_path.is_file() and sha(prof_path) == prof_meta["to_128b_sha256"]
    members = subprocess.check_output(
        ["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar", "t", str(prof_path)],
        text=True,
    ).splitlines()
    TMP.mkdir(parents=True, exist_ok=True)
    prof_members = {}
    for m in members:
        m_bytes = subprocess.check_output(
            ["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar", "p", str(prof_path), m]
        )
        m_sha = sha_bytes(m_bytes)
        if m == prof_meta["delta_member"]:
            assert m_sha == prof_meta["delta_member_sha256"]
        tmp_obj = TMP / m
        tmp_obj.write_bytes(m_bytes)
        out_isa = OUT / f"profiler_{m}.isa.json"
        subprocess.run(["python3", str(audit_py), str(tmp_obj), str(out_isa)], check=True)
        res = json.loads(out_isa.read_text(encoding="utf-8"))
        tmp_obj.unlink()
        assert not res["prohibited"], (m, res["prohibited"])
        assert not res["observed_sme_sve"], (m, res["observed_sme_sve"])
        prof_members[m] = {
            "sha256": m_sha,
            "decoded_words": res["decoded_words"],
            "prohibited": 0,
            "observed_sme_sve": 0,
        }

    summary = {
        "status": "PASS",
        "runtime_objects": rt_results,
        "profiler_archive": {
            "path": prof_meta["to_128b_path"],
            "sha256": prof_meta["to_128b_sha256"],
            "members": prof_members,
        },
    }
    dump(OUT / "changed-objects-isa.json", summary)
    return summary


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)

    assert sha(AUDITOR_SRC) == EXPECTED_AUDITOR_SHA256
    manifest_sha_before, verif_sha_before, manifest_entries = verify_candidate_manifest()
    ident = json.loads((SRC / "identity-effective.json").read_text(encoding="utf-8"))
    verif = json.loads((SRC / "verification.json").read_text(encoding="utf-8"))
    delta_doc = json.loads((SRC / "delta.json").read_text(encoding="utf-8"))

    assert ident["NRO"]["sha256"] == verif["artifacts"]["nro"]["sha256"] == EXPECTED_NRO_SHA256
    assert ident["ELF"]["sha256"] == verif["artifacts"]["elf_final"]["sha256"] == EXPECTED_ELF_SHA256
    assert ident["build_id"] == verif["artifacts"]["nro"]["build_id"] == EXPECTED_BUILD_ID
    assert sha(ELF) == EXPECTED_ELF_SHA256 and sha(NRO) == EXPECTED_NRO_SHA256

    # 1. Copy accredited audit.py verbatim
    audit_py = OUT / "audit.py"
    shutil.copy2(AUDITOR_SRC, audit_py)
    assert sha(audit_py) == EXPECTED_AUDITOR_SHA256

    # 2. Differential vs approved 133 + changed objects / profiler archive audit
    diff_133 = verify_differential_vs_133(ident, delta_doc)
    changed_audit = audit_changed_objects_and_profiler(audit_py, delta_doc)

    # 3. Full disassembly of final ELF without filters using accredited audit.py
    print("Running full audit.py on 128b-driver-profile-on133-ME1-nx2.elf ...", flush=True)
    with (OUT / "isa.log").open("w", encoding="utf-8") as logf:
        subprocess.run(
            ["python3", str(audit_py), str(ELF), str(OUT / "isa.json")],
            stdout=logf,
            stderr=subprocess.STDOUT,
            check=True,
        )
    audit = json.loads((OUT / "isa.json").read_text(encoding="utf-8"))
    assert not audit["prohibited"], audit["prohibited"][:5]
    assert len(audit["observed_sme_sve"]) == 20, len(audit["observed_sme_sve"])
    assert all(
        x[0] in ("__libgcc_arm_za_disable", "__libgcc_arm_tpidr2_save") for x in audit["observed_sme_sve"]
    )

    # 4. Raw word scan + executable segment coverage + guards + absence of 130 metadata
    b = ELF.read_bytes()
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", b)
    phoff, shoff = h[5], h[6]
    phsize, phnum, shsize, shnum, shstr = h[9:14]
    segs = [struct.unpack_from("<IIQQQQQQ", b, phoff + i * phsize) for i in range(phnum)]
    sections = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shsize) for i in range(shnum)]
    ns = sections[shstr]
    names = b[ns[4] : ns[4] + ns[5]]
    cstr = lambda buf, idx: buf[idx : buf.index(0, idx)].decode()
    name = lambda s: cstr(names, s[0])

    assert not any(
        s[5] and name(s).startswith((".lift_safe_metadata", ".lift_bounded_tail", ".lift_bounded_native"))
        for s in sections
    )

    syms: dict[str, tuple[int, int, int]] = {}
    for s in sections:
        if s[1] == 2:
            st = sections[s[6]]
            strings = b[st[4] : st[4] + st[5]]
            for off in range(s[4], s[4] + s[5], s[9]):
                n_off, info, other, idx, val, size = struct.unpack_from("<IBBHQQ", b, off)
                if n_off:
                    syms[cstr(strings, n_off)] = (val, size, idx)

    coverage = []
    counts: collections.Counter[str] = collections.Counter()
    hits = []
    for s in sections:
        if not (s[2] & 4):
            continue
        assert s[5] % 4 == 0
        coverage.append({"name": name(s), "bytes": s[5], "words": s[5] // 4, "aligned": True})
        for i, (w,) in enumerate(struct.iter_unpack("<I", b[s[4] : s[4] + s[5]])):
            if (
                (w & 0xFFFFFFE0) == 0x04E0E3E0
                or w in (0xD503447F, 0xD503467F, 0x04305A10)
                or (w & 0xFFFFFFF0) == 0xE1206200
                or (w & 0xFFFFFFE0) in (0xD53BD040, 0xD53BE040, 0xD53B4240, 0xD53BD0A0)
                or w == 0xD500401F
            ):
                counts[hex(w)] += 1
                if w != 0xD500401F:
                    hits.append({"address": hex(s[3] + i * 4), "word": hex(w)})

    expected_words = sum(s["words"] for s in coverage)
    cov = {
        "sections": coverage,
        "expected_words": expected_words,
        "decoded_instruction_words": audit["decoded_words"],
        "raw_all_executable_words": expected_words,
        "full_disassembly_no_filters": True,
        "note": "Raw sweep includes embedded data; disassembly follows ELF mapping symbols.",
    }
    dump(OUT / "coverage.json", cov)
    dump(OUT / "raw-word-scan.json", {"words": expected_words, "pattern_counts": dict(counts), "hits": hits})
    assert counts["0x4e0e3f0"] == 1
    assert sum(v for k, v in counts.items() if (int(k, 16) & 0xFFFFFFE0) == 0x04E0E3E0) == 1

    # Segment coverage
    execs = []
    for p in segs:
        if p[0] != 1 or not (p[1] & 1):
            continue
        assert not (p[1] & 2) and p[2] % 4 == 0 and p[5] % 4 == 0
        exec_secs = sorted(
            [s for s in sections if (s[2] & 4) and p[2] <= s[4] and s[4] + s[5] <= p[2] + p[5]],
            key=lambda s: s[4],
        )
        assert exec_secs
        pos = p[2]
        gaps = []
        for s in exec_secs:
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
            assert all(w[0] in (0, 0xD503201F) for w in struct.iter_unpack("<I", gap))
            gap_bytes += len(gap)
        execs.append(
            {
                "address": hex(p[3]),
                "bytes": p[5],
                "words": p[5] // 4,
                "sections": [name(s) for s in exec_secs],
                "section_words": sum(s[5] // 4 for s in exec_secs),
                "padding_words": gap_bytes // 4,
                "padding_only_zero_or_A64_NOP": True,
            }
        )
    assert execs and sum(x["section_words"] for x in execs) == expected_words
    seg_cov = {
        "status": "PASS",
        "executable_segments": execs,
        "all_executable_segments_covered_by_audited_sections_and_padding": True,
        "metadata130_absent": True,
        "candidate_modified": False,
        "physical_validation": False,
    }
    dump(OUT / "segment-coverage.json", seg_cov)

    # Readonly-zero SME guard and CBZ->RET proofs
    def bytesat(addr: int, n: int) -> bytes:
        for s in sections:
            if s[3] <= addr and addr + n <= s[3] + s[5] and s[1] != 8:
                return b[s[4] + addr - s[3] : s[4] + addr - s[3] + n]
        raise AssertionError(hex(addr))

    guardaddr = syms["__aarch64_have_sme"][0]
    assert bytesat(guardaddr, 1) == b"\x00"
    seg = next(p for p in segs if p[0] == 1 and p[3] <= guardaddr < p[3] + p[6])
    assert seg[1] == 4
    guard_proofs = []
    for sym in ("__arm_za_disable", "__arm_tpidr2_save"):
        addr, size, _ = syms[sym]
        adrp, ldrb, cbz = struct.unpack("<III", bytesat(addr, 12))
        assert (adrp & 0x9F00001F) == 0x9000000E
        assert (ldrb & 0xFFC003FF) == 0x394001CE
        assert (cbz & 0xFF00001F) == 0x3400000E
        imm = ((adrp >> 29) & 3) | (((adrp >> 5) & 0x7FFFF) << 2)
        if imm & (1 << 20):
            imm -= 1 << 21
        loaded = (addr & ~4095) + (imm << 12) + ((ldrb >> 10) & 4095)
        assert loaded == guardaddr
        offset = (cbz >> 5) & 0x7FFFF
        if offset & (1 << 18):
            offset -= 1 << 19
        target = addr + 8 + offset * 4
        assert bytesat(target, 4) == struct.pack("<I", 0xD65F03C0)
        guard_proofs.append(
            {"symbol": sym, "entry": hex(addr), "guard_address": hex(loaded), "branch_to_ret": hex(target)}
        )
        with (OUT / f"{sym}.dis").open("w", encoding="utf-8") as f:
            subprocess.run(
                ["/usr/bin/llvm-objdump-19", "-d", f"--start-address={addr}", f"--stop-address={addr + size}", str(ELF)],
                stdout=f,
                check=True,
            )

    # 5. Unwinder archive/member binding
    uw_receipt = json.loads((UW / "receipt.json").read_text(encoding="utf-8"))
    uw_arch = UW / "libgcc.a"
    uw_obj = UW / "unwind-dw2.o"
    uw_arch_sha = sha(uw_arch)
    assert uw_arch_sha == uw_receipt["private_sha256"] == ident["effective_archives"]["out/t1417-unwinder-nosve/libgcc.a"]
    uw_member = subprocess.check_output(
        ["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar", "p", str(uw_arch), "unwind-dw2.o"]
    )
    uw_obj_sha = sha(uw_obj)
    assert sha_bytes(uw_member) == uw_obj_sha == uw_receipt["object_sha256"]
    uw_dis = subprocess.check_output(["/usr/bin/llvm-objdump-19", "-d", str(uw_obj)], text=True)
    (OUT / "unwinder.dis").write_text(uw_dis, encoding="utf-8")
    uw_hits = [
        line
        for line in uw_dis.splitlines()
        if re.search(r"\b(?:cntd|rdvl|addvl|addsvl|ptrue|smstart|smstop)\b|\bz[0-9]+\.[bhsdq]\b|\bp[0-9]+\.[bhsd]\b", line)
    ]
    assert not uw_hits, uw_hits
    uw_map_needle = "/mnt/v/masseffect/me1-sw2/out/t1417-unwinder-nosve/libgcc.a(unwind-dw2.o)"
    uw_map_lines = [line.strip() for line in MAP.open("r", encoding="utf-8", errors="replace") if uw_map_needle in line]
    assert uw_map_lines
    unwinder = {
        "status": "PASS",
        "archive": "out/t1417-unwinder-nosve/libgcc.a",
        "archive_sha256": uw_arch_sha,
        "object_sha256": uw_obj_sha,
        "member_exact": True,
        "sve_sme_observations": uw_hits,
        "map_references": len(uw_map_lines),
        "scope": "Exact accepted replacement member; full linked image checked separately by audit.py.",
    }
    dump(OUT / "unwinder-binding.json", unwinder)

    # 6. Byte-exact ELF -> NRO conversion via elf2nro
    nro_bytes = NRO.read_bytes()
    assert nro_bytes[0x40:0x50].hex() == EXPECTED_BUILD_ID
    nro_size = struct.unpack_from("<I", nro_bytes, 0x18)[0]
    assert nro_bytes[nro_size : nro_size + 4] == b"ASET"
    assets = struct.unpack_from("<IIQQQQQQ", nro_bytes, nro_size)
    iconoff, iconsize, nacpoff, nacpsize, romoff, romsize = assets[2:]
    assert iconsize == 0 and romsize == 0 and nacpsize == 16384
    nacp_path = OUT / "nacp"
    nacp_path.write_bytes(nro_bytes[nro_size + nacpoff : nro_size + nacpoff + nacpsize])
    conv_nro = TMP / "converted.nro"
    subprocess.run(
        ["/opt/devkitpro/tools/bin/elf2nro", str(ELF), str(conv_nro), f"--nacp={nacp_path}"],
        check=True,
    )
    assert conv_nro.read_bytes() == nro_bytes
    conv_sha = sha(conv_nro)
    assert conv_sha == EXPECTED_NRO_SHA256
    conv_nro.unlink()

    binding = {
        "status": "PASS",
        "entire_conversion_equal": True,
        "elf2nro_verified": True,
        "nro_sha256": EXPECTED_NRO_SHA256,
        "elf_sha256": EXPECTED_ELF_SHA256,
        "build_id": EXPECTED_BUILD_ID,
    }
    dump(OUT / "binding.json", binding)

    # 7. Publish isa-final.json and verify candidate immutability
    final_doc = {
        "task": "T1641 (ISA completa del perfil 128b sobre 133)",
        "verdict": "PASS",
        "status": "PASS",
        "scope": "FULL",
        "scope_policy": "#745",
        "candidate_dir": "out/128b-on133-driver-profile-prepared",
        "auxiliary_dir": "out/128b-on133-driver-profile-isa",
        "published_verdict_path": "out/128b-on133-driver-profile-prepared/isa-final.json",
        "build_id": EXPECTED_BUILD_ID,
        "commits": verif["commits"],
        "hashes": {
            "nro_sha256": EXPECTED_NRO_SHA256,
            "elf_sha256": EXPECTED_ELF_SHA256,
            "map_sha256": manifest_entries["128b-driver-profile-on133-ME1.map"],
            "identity_effective_sha256": manifest_entries["identity-effective.json"],
            "verification_json_sha256": verif_sha_before,
            "candidate_sha256sums_sha256": manifest_sha_before,
            "auditor_sha256": EXPECTED_AUDITOR_SHA256,
            "accredited_auditor_sha256": EXPECTED_AUDITOR_SHA256,
            "base_133_nro_sha256": EXPECTED_BASE_133_NRO_SHA256,
            "base_133_elf_sha256": EXPECTED_BASE_133_ELF_SHA256,
            "profiler_archive_sha256": delta_doc["archive_replaced"]["to_128b_sha256"],
            "unwinder_archive_sha256": uw_arch_sha,
            "unwinder_object_sha256": uw_obj_sha,
        },
        "differential_vs_133": diff_133,
        "changed_objects_audit": changed_audit,
        "binding": binding,
        "coverage": cov,
        "segment_coverage": seg_cov,
        "prohibited_count": 0,
        "unguarded_unwinder_cntd": 0,
        "isa_exception_active": False,
        "remaining_conditional_observations": 20,
        "guard": {
            "symbol": "__aarch64_have_sme",
            "address": hex(guardaddr),
            "value": 0,
            "segment_flags": seg[1],
            "readonly": True,
        },
        "guard_proofs": guard_proofs,
        "unwinder": unwinder,
        "input_manifest": {
            "status": "PASS",
            "files": len(manifest_entries),
            "unchanged_after_audit": True,
            "sha256": manifest_sha_before,
            "verification_json_unchanged": True,
            "note": "Only out/128b-on133-driver-profile-prepared/isa-final.json was added per T1641; all 18 SHA256SUMS files and verification.json are unchanged.",
        },
        "candidate_modified": False,
        "candidate_recompiled": False,
        "physical_validation": False,
        "auditor_note_clarification": (
            "Legacy auditor note preserved verbatim; five historical unwinder cntd absent. "
            "Sole remaining cntd (0x4e0e3f0) is in readonly-zero guarded helper."
        ),
        "reproduce": "wsl -d Ubuntu -- python3 scripts/t1641/run.py",
    }

    final_path = SRC / "isa-final.json"
    dump(OUT / "result.json", final_doc)
    dump(final_path, final_doc)

    # Re-verify all 18 candidate files + SHA256SUMS + verification.json untouched
    manifest_sha_after, verif_sha_after, _ = verify_candidate_manifest()
    assert manifest_sha_after == manifest_sha_before
    assert verif_sha_after == verif_sha_before

    recipe_lines = [
        "V:/masseffect/me1-sw2/out/128b-on133-driver-profile-isa/RECIPE.txt",
        "T1641 (ISA completa del perfil 128b sobre 133). Dictamen publicado en V:/masseffect/me1-sw2/out/128b-on133-driver-profile-prepared/isa-final.json.",
        f"NRO SHA256 {EXPECTED_NRO_SHA256}; ELF final SHA256 {EXPECTED_ELF_SHA256}; build ID {EXPECTED_BUILD_ID}.",
        f"Alcance COMPLETO (#745): cambian 4/66 objetos runtime y T1214_PROFILER_LIB (libguest_profiler_switch.a) sobre 133 aprobado ({EXPECTED_BASE_133_NRO_SHA256}); 466 corpus, 62 runtime (incl. lift_savedata.o) y 13 archivos/driver/unwinder identicos por hash.",
        f"PASS: {cov['decoded_instruction_words']} palabras decodificadas, {cov['raw_all_executable_words']} barridas raw, 0 prohibidas, 20 observaciones SME/SVE solo en helpers con guarda readonly-zero, unwinder privado verificado ({len(uw_map_lines)} refs mapa), ELF->NRO identico byte a byte via elf2nro, 4 objetos runtime ON y 4 miembros del profiler limpios.",
        "Reproducir: wsl -d Ubuntu -- python3 scripts/t1641/run.py (sin recompilar ni modificar candidato).",
    ]
    (OUT / "RECIPE.txt").write_text("\n".join(recipe_lines) + "\n", encoding="utf-8")

    aux_files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (OUT / "SHA256SUMS").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in aux_files),
        encoding="utf-8",
    )

    print("PASS T1641 ISA 128b-on-133 COMPLETE")
    print("isa-final.json SHA256:", sha(final_path))
    print("NRO SHA256:", EXPECTED_NRO_SHA256)
    print("ELF SHA256:", EXPECTED_ELF_SHA256)
    print("decoded_words:", cov["decoded_instruction_words"], "raw_words:", cov["raw_all_executable_words"])


if __name__ == "__main__":
    main()
