#!/usr/bin/env python3
"""T1675 (ISA completa del 128c perfil visible sobre 133): reuses accredited
audit.py (SHA256 0c40c3f9...) with full #745 scope, audits changed runtime
objects, profiler archive members, and C++ consumer buffer_cache.cpp.o, verifies
unwinder, readonly-zero SME guards, executable segment coverage, and byte-exact
elf2nro conversion.

Binds verdict strictly to immutable NRO/ELF/MAP/object SHA256 hashes (not to any
READY label or dictionary in progress). Never recompiles or modifies any
candidate artifact; publishes out/128c-profile-visible-prepared/isa-final.json
and auxiliary evidence in out/128c-profile-visible-isa/.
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
SRC = OUT_ROOT / "128c-profile-visible-prepared"
OUT = OUT_ROOT / "128c-profile-visible-isa"
TMP = Path("/tmp/me1-build/t1675-isa128c")
REF_128B = OUT_ROOT / "128b-on133-driver-profile-prepared"
REF_133 = OUT_ROOT / "133-savedata-names-prepared"
PROF_FIX = OUT_ROOT / "profile-lifecycle-fix"
UW = OUT_ROOT / "t1417-unwinder-nosve"
AUDITOR_SRC = OUT_ROOT / "isa-candidate-runner/templates/audit.py"
AR = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar"

EXPECTED_AUDITOR_SHA256 = "0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c"
EXPECTED_NRO_SHA256 = "237810538f69d2ce054e09d039e3569d8e1e3e4cdcd73f8397df358e5a538425"
EXPECTED_ELF_SHA256 = "816531faf22b8ac0b33f9fca756dcacdb15388381e178f292e2ab161201c16c6"
EXPECTED_MAP_SHA256 = "fa2d39959c20b7f959b98e7d9c65ddaae1f3760820073e644bca3919aabc51e1"
EXPECTED_BUILD_ID = "14191fc0119f95bbffad68f01bae2f3b"

EXPECTED_REF_128B_NRO_SHA256 = "06ae08c48663b9f838ce5d4237e947a9a15e32a0cf3ed6d97a1f71e94c8bea8f"
EXPECTED_REF_128B_ELF_SHA256 = "dfeebb2f8bbf3a84e9e6761b2c46977a90fe43d5adf0f0bf10802e1c5f8e1e70"
EXPECTED_REF_133_NRO_SHA256 = "bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe"
EXPECTED_REF_133_ELF_SHA256 = "3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6"

ELF = SRC / "128c-profile-visible-on133-ME1-nx2.elf"
NRO = SRC / "128c-profile-visible-on133-ME1.nro"
MAP = SRC / "128c-profile-visible-on133-ME1.map"
PROF_ARCHIVE = SRC / "libguest_profiler_switch-128c.a"
VC_ARCHIVE = PROF_FIX / "libshadps4_videocore_sw2-t1662.a"
BC_MEMBER = "src__video_core__buffer_cache__buffer_cache.cpp.o"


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


def audit_single_object(audit_py: Path, obj_path: Path, out_isa: Path) -> dict:
    subprocess.run(["python3", str(audit_py), str(obj_path), str(out_isa)], check=True)
    res = json.loads(out_isa.read_text(encoding="utf-8"))
    assert not res["prohibited"], (str(obj_path), res["prohibited"])
    assert not res["observed_sme_sve"], (str(obj_path), res["observed_sme_sve"])
    return {
        "decoded_words": res["decoded_words"],
        "prohibited": 0,
        "observed_sme_sve": 0,
    }


def audit_changed_components(audit_py: Path, recipe: dict) -> dict:
    # 1. Changed runtime objects (lift_session.o, lift_overlay.o)
    rt_results = {}
    for name in ("lift_session.o", "lift_overlay.o"):
        meta = recipe["c_objects"][name]
        obj_path = Path("/mnt/v/masseffect/me1-sw2") / meta["path"]
        assert obj_path.is_file() and sha(obj_path) == meta["sha256"], name
        info = audit_single_object(audit_py, obj_path, OUT / f"{name}.isa.json")
        rt_results[name] = {
            "path": meta["path"],
            "sha256": meta["sha256"],
            "commit": meta["commit"],
            **info,
        }

    # 2. Profiler archive libguest_profiler_switch-128c.a (all 4 members, noting 2 changed + 2 inherited)
    prof_sha = sha(PROF_ARCHIVE)
    members = subprocess.check_output([AR, "t", str(PROF_ARCHIVE)], text=True).splitlines()
    prof_members = {}
    for m in members:
        m_bytes = subprocess.check_output([AR, "p", str(PROF_ARCHIVE), m])
        m_sha = sha_bytes(m_bytes)
        if m == "profiler.c.o":
            assert m_sha == recipe["c_objects"]["profiler.o"]["sha256"]
        elif m == "switch_capture.c.o":
            assert m_sha == recipe["c_objects"]["switch_capture.o"]["sha256"]
        tmp_obj = TMP / f"prof_{m}"
        tmp_obj.write_bytes(m_bytes)
        info = audit_single_object(audit_py, tmp_obj, OUT / f"profiler_{m}.isa.json")
        tmp_obj.unlink()
        prof_members[m] = {
            "sha256": m_sha,
            "changed_vs_128b": m in ("profiler.c.o", "switch_capture.c.o"),
            **info,
        }

    # 3. Changed C++ consumer buffer_cache.cpp.o (standalone + archive member identity check)
    bc_meta = recipe["cpp_consumer"]
    bc_path = Path("/mnt/v/masseffect/me1-sw2") / bc_meta["path"]
    assert bc_path.is_file() and sha(bc_path) == bc_meta["sha256"]
    vc_sha = sha(VC_ARCHIVE)
    assert vc_sha == recipe["renderer_archive"]["sha256"]
    vc_member_bytes = subprocess.check_output([AR, "p", str(VC_ARCHIVE), BC_MEMBER])
    assert sha_bytes(vc_member_bytes) == bc_meta["sha256"]
    bc_info = audit_single_object(audit_py, bc_path, OUT / "buffer_cache.cpp.o.isa.json")

    summary = {
        "status": "PASS",
        "runtime_objects_changed": rt_results,
        "profiler_archive": {
            "path": "out/128c-profile-visible-prepared/libguest_profiler_switch-128c.a",
            "sha256": prof_sha,
            "members": prof_members,
        },
        "cpp_consumer_changed": {
            "member": BC_MEMBER,
            "object_path": bc_meta["path"],
            "object_sha256": bc_meta["sha256"],
            "archive_path": recipe["renderer_archive"]["path"],
            "archive_sha256": vc_sha,
            "archive_member_exact": True,
            "unchanged_renderer_members_count": 186,
            "unchanged_renderer_members_status": "conservados por hash, sin acreditar",
            **bc_info,
        },
    }
    dump(OUT / "changed-objects-isa.json", summary)
    return summary


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True, exist_ok=True)

    assert sha(AUDITOR_SRC) == EXPECTED_AUDITOR_SHA256
    assert sha(NRO) == EXPECTED_NRO_SHA256, "NRO SHA256 mismatch"
    assert sha(ELF) == EXPECTED_ELF_SHA256, "ELF SHA256 mismatch"
    assert sha(MAP) == EXPECTED_MAP_SHA256, "MAP SHA256 mismatch"

    recipe = json.loads((PROF_FIX / "compose-recipe.json").read_text(encoding="utf-8"))
    ref_128b_isa = json.loads((REF_128B / "isa-final.json").read_text(encoding="utf-8"))
    ref_133_isa = json.loads((REF_133 / "isa-final.json").read_text(encoding="utf-8"))
    assert ref_128b_isa["status"] == "PASS"
    assert ref_128b_isa["hashes"]["nro_sha256"] == EXPECTED_REF_128B_NRO_SHA256
    assert ref_128b_isa["hashes"]["elf_sha256"] == EXPECTED_REF_128B_ELF_SHA256
    assert ref_133_isa["status"] == "PASS"
    assert ref_133_isa["hashes"]["nro_sha256"] == EXPECTED_REF_133_NRO_SHA256
    assert ref_133_isa["hashes"]["elf_sha256"] == EXPECTED_REF_133_ELF_SHA256

    # 1. Copy accredited audit.py verbatim
    audit_py = OUT / "audit.py"
    shutil.copy2(AUDITOR_SRC, audit_py)
    assert sha(audit_py) == EXPECTED_AUDITOR_SHA256

    # 2. Audit changed runtime objects, profiler archive members, and C++ consumer
    changed_audit = audit_changed_components(audit_py, recipe)

    # 3. Full disassembly of final ELF without filters using accredited audit.py
    print("Running full audit.py on 128c-profile-visible-on133-ME1-nx2.elf ...", flush=True)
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

    # 5. Unwinder archive/member binding + map selection check
    uw_receipt = json.loads((UW / "receipt.json").read_text(encoding="utf-8"))
    uw_arch = UW / "libgcc.a"
    uw_obj = UW / "unwind-dw2.o"
    uw_arch_sha = sha(uw_arch)
    assert uw_arch_sha == uw_receipt["private_sha256"]
    uw_member = subprocess.check_output([AR, "p", str(uw_arch), "unwind-dw2.o"])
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
    assert sha(conv_nro) == EXPECTED_NRO_SHA256
    conv_nro.unlink()

    binding = {
        "status": "PASS",
        "entire_conversion_equal": True,
        "elf2nro_verified": True,
        "nro_sha256": EXPECTED_NRO_SHA256,
        "elf_sha256": EXPECTED_ELF_SHA256,
        "map_sha256": EXPECTED_MAP_SHA256,
        "build_id": EXPECTED_BUILD_ID,
    }
    dump(OUT / "binding.json", binding)

    # 7. Publish isa-final.json bound strictly to immutable hashes
    final_doc = {
        "task": "T1675 (ISA completa del 128c perfil visible sobre 133)",
        "verdict": "PASS",
        "status": "PASS",
        "scope": "FULL",
        "scope_policy": "#745",
        "scope_reason": (
            "Decision #745 requires full ISA audit when corpus, runtime, or driver changes. "
            "Relative to approved 128b-on-133, 128c replaces lift_session.o, lift_overlay.o, "
            "libguest_profiler_switch-128c.a (profiler.c.o, switch_capture.c.o) and C++ consumer "
            "src__video_core__buffer_cache__buffer_cache.cpp.o inside libshadps4_videocore_sw2-t1662.a. "
            "Full final-ELF ISA audit plus dedicated audits of all changed runtime/profiler/C++ objects were executed."
        ),
        "verdict_bound_to": "immutable_artifact_hashes_not_ready_label",
        "candidate_dir": "out/128c-profile-visible-prepared",
        "auxiliary_dir": "out/128c-profile-visible-isa",
        "published_verdict_path": "out/128c-profile-visible-prepared/isa-final.json",
        "build_id": EXPECTED_BUILD_ID,
        "references": {
            "base_128b_on133": {
                "isa_path": "out/128b-on133-driver-profile-prepared/isa-final.json",
                "isa_status": "PASS",
                "nro_sha256": EXPECTED_REF_128B_NRO_SHA256,
                "elf_sha256": EXPECTED_REF_128B_ELF_SHA256,
            },
            "base_133": {
                "isa_path": "out/133-savedata-names-prepared/isa-final.json",
                "isa_status": "PASS",
                "nro_sha256": EXPECTED_REF_133_NRO_SHA256,
                "elf_sha256": EXPECTED_REF_133_ELF_SHA256,
            },
        },
        "hashes": {
            "nro_sha256": EXPECTED_NRO_SHA256,
            "elf_sha256": EXPECTED_ELF_SHA256,
            "map_sha256": EXPECTED_MAP_SHA256,
            "auditor_sha256": EXPECTED_AUDITOR_SHA256,
            "accredited_auditor_sha256": EXPECTED_AUDITOR_SHA256,
            "profiler_archive_sha256": changed_audit["profiler_archive"]["sha256"],
            "renderer_archive_sha256": changed_audit["cpp_consumer_changed"]["archive_sha256"],
            "buffer_cache_object_sha256": changed_audit["cpp_consumer_changed"]["object_sha256"],
            "unwinder_archive_sha256": uw_arch_sha,
            "unwinder_object_sha256": uw_obj_sha,
        },
        "changed_objects_audit": changed_audit,
        "inherited_objects": "conservados por hash, sin nueva acreditacion de compilacion",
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
        "candidate_modified": False,
        "candidate_recompiled": False,
        "ftp_used": False,
        "physical_validation": False,
        "dictionary_note": "Audit bound strictly to immutable ELF/NRO/MAP/object hashes; dictionary finalization does not block or invalidate ISA.",
        "reproduce": "wsl -d Ubuntu -- python3 scripts/t1675/run.py",
    }

    final_path = SRC / "isa-final.json"
    dump(OUT / "result.json", final_doc)
    dump(final_path, final_doc)

    # Re-verify ELF/NRO/MAP hashes untouched after audit
    assert sha(NRO) == EXPECTED_NRO_SHA256
    assert sha(ELF) == EXPECTED_ELF_SHA256
    assert sha(MAP) == EXPECTED_MAP_SHA256

    aux_files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (OUT / "SHA256SUMS").write_text(
        "".join(f"{sha(p)}  {p.name}\n" for p in aux_files),
        encoding="utf-8",
    )

    # Clean up WSL temporary directory
    shutil.rmtree(TMP, ignore_errors=True)

    print("PASS T1675 ISA 128c COMPLETE")
    print("isa-final.json SHA256:", sha(final_path))
    print("NRO SHA256:", EXPECTED_NRO_SHA256)
    print("ELF SHA256:", EXPECTED_ELF_SHA256)
    print("decoded_words:", cov["decoded_instruction_words"], "raw_words:", cov["raw_all_executable_words"])


if __name__ == "__main__":
    main()
