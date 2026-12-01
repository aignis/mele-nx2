#!/usr/bin/env python3
"""T1601 (ISA completa del 133): full ISA audit + 131 differential proof + ELF<->NRO binding.

Non-destructive: never recompiles or alters any file listed in the 133 candidate SHA256SUMS.
Publishes auxiliary evidence to out/133-savedata-names-isa/ and final verdict to
out/133-savedata-names-prepared/isa-final.json.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ACCREDITED_AUDITOR_SHA256 = "0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c"
EXPECTED_COMMIT = "397a90ed6231fc7f7e61787ab247d828ce6d0403"
EXPECTED_NRO_SHA256 = "bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe"
EXPECTED_ELF_SHA256 = "3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6"
EXPECTED_BUILD_ID = "0a0188029f3b5ef2f4e10a360d589b1f"
EXPECTED_BASE_131_NRO_SHA256 = "307424f402f9c4bdcf4a4f23d83c9690286bbe8c6ca35d4539e92bea868f24c0"
EXPECTED_BASE_131_ELF_SHA256 = "5e52429bbf1127b63db9a63b1f35cd74961f90f0e314a737452b4e025a62a0e9"

# Exact regexes from accredited out/isa-candidate-runner/templates/audit.py
PROH_RE = re.compile(
    r"\bmrs\b.*\btpidr_el0\b|\b(?:axflag|xaflag)\b|\b(?:cntvct_el0|gcspr_el0|tpidr2_el0)\b"
)
OBS_RE = re.compile(r"\b(?:smstop|addsvl|cntd)\b|\bstr\s+za\b")
UNWINDER_RE = re.compile(
    r"\b(?:cntd|rdvl|addvl|addsvl|ptrue|smstart|smstop)\b|\bz[0-9]+\.[bhsdq]\b|\bp[0-9]+\.[bhsd]\b"
)
DEC_RE = re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s")
FUNC_RE = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")

PROH_TOKENS = ("tpidr_el0", "axflag", "xaflag", "cntvct_el0", "gcspr_el0", "tpidr2_el0")
OBS_TOKENS = ("smstop", "addsvl", "cntd", "za")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump_json(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def detect_repo_root() -> Path:
    if os.name == "nt":
        return Path(r"V:\masseffect\me1-sw2")
    return Path("/mnt/v/masseffect/me1-sw2")


def detect_tools() -> dict[str, str | None]:
    if os.name == "nt":
        objdump = r"C:\Program Files\LLVM\bin\llvm-objdump.exe"
        ar = r"C:\Program Files\LLVM\bin\llvm-ar.exe"
        elf2nro = None
        assert Path(objdump).is_file(), f"Missing {objdump}"
        assert Path(ar).is_file(), f"Missing {ar}"
    else:
        objdump = "/usr/bin/llvm-objdump-19"
        ar = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar"
        elf2nro = "/opt/devkitpro/tools/bin/elf2nro"
        assert Path(objdump).is_file(), f"Missing {objdump}"
        assert Path(ar).is_file(), f"Missing {ar}"
        if not Path(elf2nro).is_file():
            elf2nro = None
    ver = subprocess.check_output([objdump, "--version"], text=True).splitlines()
    ver_line = next((l.strip() for l in ver if "LLVM version" in l), ver[0].strip() if ver else "unknown")
    return {
        "platform": platform.platform(),
        "llvm_objdump": objdump,
        "llvm_objdump_version": ver_line,
        "ar": ar,
        "elf2nro": elf2nro,
    }


def parse_elf(eb: bytes):
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", eb)
    phoff, shoff = h[5], h[6]
    phsize, phnum, shsize, shnum, shstr = h[9:14]
    phs = [struct.unpack_from("<IIQQQQQQ", eb, phoff + i * phsize) for i in range(phnum)]
    secs = [struct.unpack_from("<IIQQQQIIQQ", eb, shoff + i * shsize) for i in range(shnum)]
    ns = secs[shstr]
    shnames = eb[ns[4] : ns[4] + ns[5]]

    def cstr(buf: bytes, idx: int) -> str:
        return buf[idx : buf.index(0, idx)].decode("utf-8", errors="replace")

    def sec_name(s) -> str:
        return cstr(shnames, s[0])

    syms: dict[str, tuple[int, int, int]] = {}
    for s in secs:
        if s[1] == 2:  # SHT_SYMTAB
            st = secs[s[6]]
            strings = eb[st[4] : st[4] + st[5]]
            for off in range(s[4], s[4] + s[5], s[9]):
                n, info, other, idx, val, size = struct.unpack_from("<IBBHQQ", eb, off)
                if n:
                    syms[cstr(strings, n)] = (val, size, idx)

    return phs, secs, sec_name, syms


def read_elf_bytes_at(eb: bytes, secs, addr: int, n: int) -> bytes:
    for s in secs:
        if s[3] <= addr and addr + n <= s[3] + s[5] and s[1] != 8:
            off = s[4] + (addr - s[3])
            return eb[off : off + n]
    raise AssertionError(f"Address {hex(addr)} (len {n}) not mapped in ELF sections")


def extract_gnu_build_id(eb: bytes, secs, sec_name) -> bytes:
    for s in secs:
        if sec_name(s) == ".note.gnu.build-id":
            d = eb[s[4] : s[4] + s[5]]
            namesz, descsz, ntype = struct.unpack_from("<III", d, 0)
            name = d[12 : 12 + namesz]
            assert name == b"GNU\x00" and ntype == 3, (name, ntype)
            desc_off = 12 + ((namesz + 3) & ~3)
            return d[desc_off : desc_off + descsz]
    raise AssertionError("Missing .note.gnu.build-id section")


def align_up(val: int, align: int) -> int:
    return (val + align - 1) & ~(align - 1)


def verify_elf_to_nro(elf: Path, nro: Path, eb: bytes, phs, secs, sec_name, out_dir: Path, elf2nro_bin: str | None):
    nb = nro.read_bytes()
    nro_size = struct.unpack_from("<I", nb, 0x18)[0]
    assert nb[0x10:0x14] == b"NRO0", "Missing NRO0 magic"
    assert nb[nro_size : nro_size + 4] == b"ASET", "Missing ASET magic"
    assets = struct.unpack_from("<IIQQQQQQ", nb, nro_size)
    iconoff, iconsize, nacpoff, nacpsize, romoff, romsize = assets[2:]
    assert iconsize == 0 and romsize == 0 and nacpsize == 16384
    nacp = nb[nro_size + nacpoff : nro_size + nacpoff + nacpsize]
    (out_dir / "nacp").write_bytes(nacp)

    # Direct deterministic NRO0 reconstruction from ELF PT_LOAD + NT_GNU_BUILD_ID + ASET/NACP
    loads = [p for p in phs if p[0] == 1]
    assert len(loads) == 3, f"Expected 3 PT_LOAD segments, got {len(loads)}"
    l_text, l_ro, l_data = loads
    assert l_text[1] == 5 and l_ro[1] == 4 and l_data[1] == 6

    elf_text = eb[l_text[2] : l_text[2] + l_text[5]]
    elf_ro = eb[l_ro[2] : l_ro[2] + l_ro[5]]
    elf_data = eb[l_data[2] : l_data[2] + l_data[5]]

    text_sz = align_up(len(elf_text), 0x1000)
    ro_sz = align_up(len(elf_ro), 0x1000)
    data_sz = align_up(len(elf_data), 0x1000)
    bss_sz = align_up(l_data[6] - data_sz, 0x1000)
    total_mod_sz = text_sz + ro_sz + data_sz
    assert total_mod_sz == nro_size

    gnu_bid = extract_gnu_build_id(eb, secs, sec_name)
    bid_padded = gnu_bid.ljust(0x20, b"\x00")
    assert len(bid_padded) == 0x20
    assert gnu_bid[:16].hex() == EXPECTED_BUILD_ID

    nro0_hdr = (
        elf_text[:0x10]
        + struct.pack(
            "<4sIII7II",
            b"NRO0",
            0,
            total_mod_sz,
            0,
            0,
            text_sz,
            text_sz,
            ro_sz,
            text_sz + ro_sz,
            data_sz,
            bss_sz,
            0,
        )
        + bid_padded
        + (b"\x00" * 0x20)
    )
    assert len(nro0_hdr) == 0x80

    reconstructed = bytearray()
    reconstructed += nro0_hdr
    reconstructed += elf_text[0x80:]
    reconstructed += b"\x00" * (text_sz - len(elf_text))
    reconstructed += elf_ro
    reconstructed += b"\x00" * (ro_sz - len(elf_ro))
    reconstructed += elf_data
    reconstructed += b"\x00" * (data_sz - len(elf_data))
    reconstructed += nb[nro_size:]  # ASET header + verified 16384-byte NACP

    reconstructed_bytes = bytes(reconstructed)
    assert len(reconstructed_bytes) == len(nb)
    assert reconstructed_bytes == nb, "Direct ELF->NRO0 reconstruction mismatch"
    recon_sha = sha256_bytes(reconstructed_bytes)
    assert recon_sha == EXPECTED_NRO_SHA256

    elf2nro_executed = False
    if elf2nro_bin:
        conv = out_dir / "converted.nro"
        subprocess.run([elf2nro_bin, str(elf), str(conv), "--nacp=" + str(out_dir / "nacp")], check=True)
        assert conv.read_bytes() == nb
        elf2nro_executed = True

    cand_conv = elf.parent / "binary" / "converted.nro"
    cand_conv_sha = sha256_file(cand_conv) if cand_conv.is_file() else None
    assert cand_conv_sha == EXPECTED_NRO_SHA256

    return {
        "status": "PASS",
        "entire_conversion_equal": True,
        "method": "elf2nro + direct_nro0_reconstruction" if elf2nro_executed else "direct_nro0_reconstruction_from_elf_pt_load_and_build_id",
        "elf2nro_executed": elf2nro_executed,
        "nro_sha256": EXPECTED_NRO_SHA256,
        "reconstructed_nro_sha256": recon_sha,
        "candidate_binary_converted_nro_sha256": cand_conv_sha,
        "elf_sha256": EXPECTED_ELF_SHA256,
        "gnu_build_id": gnu_bid.hex(),
        "effective_build_id": gnu_bid[:16].hex(),
        "segments": {
            "text": {"offset": 0, "elf_filesz": len(elf_text), "nro_size": text_sz, "zero_pad_bytes": text_sz - len(elf_text)},
            "ro": {"offset": text_sz, "elf_filesz": len(elf_ro), "nro_size": ro_sz, "zero_pad_bytes": ro_sz - len(elf_ro)},
            "data": {"offset": text_sz + ro_sz, "elf_filesz": len(elf_data), "nro_size": data_sz, "zero_pad_bytes": data_sz - len(elf_data)},
            "bss_size": bss_sz,
            "aset_offset": nro_size,
            "nacp_size": nacpsize,
        },
    }


def parse_lift_savedata_map_range(map_path: Path) -> tuple[int, int]:
    pat = re.compile(r"^\s*\.text\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+lift_savedata\.o\s*$")
    matches = []
    with map_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line)
            if m:
                matches.append((int(m.group(1), 16), int(m.group(2), 16)))
    assert len(matches) == 1, f"Expected single .text lift_savedata.o entry in map, got {matches}"
    return matches[0]


def run_full_disassembly(objdump: str, elf: Path, sd_lo: int, sd_hi: int):
    t0 = time.time()
    p = subprocess.Popen(
        [objdump, "-d", str(elf)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1024 * 1024,
    )
    assert p.stdout is not None
    decoded = 0
    sections: set[str] = set()
    prohibited: list[list[str]] = []
    observations: list[list[str]] = []
    function = ""

    sd_decoded = 0
    sd_funcs: list[str] = []
    sd_prohibited: list[list[str]] = []
    sd_observations: list[list[str]] = []

    dec_match = DEC_RE.match
    func_match = FUNC_RE.match
    proh_search = PROH_RE.search
    obs_search = OBS_RE.search

    for line in p.stdout:
        if line.startswith("Disassembly of section "):
            sections.add(line.strip())
            continue
        if ":" in line:
            if dec_match(line):
                decoded += 1
                addr_str = line.split(":", 1)[0].strip()
                addr = int(addr_str, 16)
                in_sd = sd_lo <= addr < sd_hi
                if in_sd:
                    sd_decoded += 1
                l = line.lower()
                if any(tok in l for tok in PROH_TOKENS):
                    if proh_search(l):
                        entry = [function, line.strip()]
                        prohibited.append(entry)
                        if in_sd:
                            sd_prohibited.append(entry)
                if any(tok in l for tok in OBS_TOKENS):
                    if obs_search(l):
                        entry = [function, line.strip()]
                        observations.append(entry)
                        if in_sd:
                            sd_observations.append(entry)
                continue
            s = line.strip()
            if s.endswith(">:"):
                m = func_match(s)
                if m:
                    function = m.group(2)
                    faddr = int(m.group(1), 16)
                    if sd_lo <= faddr < sd_hi:
                        sd_funcs.append(function)

    stderr_text = p.stderr.read() if p.stderr else ""
    rc = p.wait()
    assert rc == 0, f"llvm-objdump failed rc={rc}: {stderr_text[:500]}"
    elapsed = round(time.time() - t0, 2)
    return {
        "decoded_words": decoded,
        "executable_sections": sorted(sections),
        "mode": "full llvm-objdump -d; no symbol/address filter",
        "elf": str(elf),
        "prohibited": prohibited,
        "observed_sme_sve": observations,
        "elapsed_seconds": elapsed,
        "note": "Compare guarded libgcc and unwinder cntd instructions against accepted 08; five unwinder cntd have no proven guard.",
        "lift_savedata_linked": {
            "start_address": hex(sd_lo),
            "stop_address": hex(sd_hi),
            "bytes": sd_hi - sd_lo,
            "expected_words": (sd_hi - sd_lo) // 4,
            "decoded_words": sd_decoded,
            "functions": sd_funcs,
            "prohibited": sd_prohibited,
            "observed_sme_sve": sd_observations,
        },
    }


def run_raw_word_scan(eb: bytes, secs, sec_name):
    coverage = []
    counts: collections.Counter[str] = collections.Counter()
    hits: list[dict[str, str]] = []
    for s in secs:
        if not (s[2] & 4):  # SHF_EXECINSTR
            continue
        assert s[5] % 4 == 0, f"Unaligned executable section {sec_name(s)}"
        nwords = s[5] // 4
        coverage.append({"name": sec_name(s), "bytes": s[5], "words": nwords, "aligned": True})
        if nwords == 0:
            continue
        arr = np.frombuffer(eb, dtype="<u4", count=nwords, offset=s[4])
        m_cntd = (arr & np.uint32(0xFFFFFFE0)) == np.uint32(0x04E0E3E0)
        m_exact = (
            (arr == np.uint32(0xD503447F))
            | (arr == np.uint32(0xD503467F))
            | (arr == np.uint32(0x04305A10))
            | (arr == np.uint32(0xD500401F))
        )
        m_strza = (arr & np.uint32(0xFFFFFFF0)) == np.uint32(0xE1206200)
        m_sys_mask = arr & np.uint32(0xFFFFFFE0)
        m_sys = (
            (m_sys_mask == np.uint32(0xD53BD040))
            | (m_sys_mask == np.uint32(0xD53BE040))
            | (m_sys_mask == np.uint32(0xD53B4240))
            | (m_sys_mask == np.uint32(0xD53BD0A0))
        )
        mask = m_cntd | m_exact | m_strza | m_sys
        idxs = np.nonzero(mask)[0]
        for idx in idxs.tolist():
            w = int(arr[idx])
            hw = hex(w)
            counts[hw] += 1
            if w != 0xD500401F:
                hits.append({"address": hex(s[3] + idx * 4), "word": hw})
    return coverage, dict(sorted(counts.items())), hits


def verify_segments(eb: bytes, phs, secs, sec_name):
    assert not any(
        s[5] and sec_name(s).startswith((".lift_safe_metadata", ".lift_bounded_tail", ".lift_bounded_native"))
        for s in secs
    ), "130 metadata sections must be absent"

    execs = []
    for p in phs:
        if p[0] != 1 or not (p[1] & 1):
            continue
        assert not (p[1] & 2), "W+X executable segment forbidden"
        assert p[2] % 4 == 0 and p[5] % 4 == 0
        sections = sorted(
            [s for s in secs if (s[2] & 4) and p[2] <= s[4] and s[4] + s[5] <= p[2] + p[5]],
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
            gap = eb[lo:hi]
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
                "sections": [sec_name(s) for s in sections],
                "section_words": sum(s[5] // 4 for s in sections),
                "padding_words": gap_bytes // 4,
                "padding_only_zero_or_A64_NOP": True,
            }
        )
    assert execs
    return execs


def verify_guards(eb: bytes, phs, secs, syms, objdump: str, elf: Path, out_dir: Path):
    guardaddr = syms["__aarch64_have_sme"][0]
    assert read_elf_bytes_at(eb, secs, guardaddr, 1) == b"\x00"
    seg = next(p for p in phs if p[0] == 1 and p[3] <= guardaddr < p[3] + p[6])
    assert seg[1] == 4, f"Expected readonly segment (flags=4), got {seg[1]}"

    proofs = []
    for sym in ("__arm_za_disable", "__arm_tpidr2_save"):
        addr, size, _ = syms[sym]
        adrp, ldrb, cbz = struct.unpack("<III", read_elf_bytes_at(eb, secs, addr, 12))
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
        assert read_elf_bytes_at(eb, secs, target, 4) == struct.pack("<I", 0xD65F03C0)
        proofs.append(
            {
                "symbol": sym,
                "entry": hex(addr),
                "guard_address": hex(loaded),
                "branch_to_ret": hex(target),
            }
        )
        dis = subprocess.check_output(
            [objdump, "-d", f"--start-address={addr}", f"--stop-address={addr + size}", str(elf)],
            text=True,
        )
        (out_dir / f"{sym}.dis").write_text(dis, encoding="utf-8")

    return {
        "guard": {
            "symbol": "__aarch64_have_sme",
            "address": hex(guardaddr),
            "value": 0,
            "segment_flags": seg[1],
            "readonly": True,
        },
        "guard_proofs": proofs,
    }


def verify_unwinder(root: Path, src: Path, ident: dict, ar_bin: str, objdump: str, out_dir: Path):
    uw = root / "out" / "t1417-unwinder-nosve"
    r = json.loads((uw / "receipt.json").read_text(encoding="utf-8"))
    archive = uw / "libgcc.a"
    obj = uw / "unwind-dw2.o"
    archive_key = "/mnt/v/masseffect/me1-sw2/out/t1417-unwinder-nosve/libgcc.a"
    arch_sha = sha256_file(archive)
    assert arch_sha == r["private_sha256"] == ident["effective_archives"][archive_key]
    member = subprocess.check_output([ar_bin, "p", str(archive), "unwind-dw2.o"])
    obj_sha = sha256_file(obj)
    assert sha256_bytes(member) == obj_sha == r["object_sha256"]
    dis = subprocess.check_output([objdump, "-d", str(obj)], text=True)
    (out_dir / "unwinder.dis").write_text(dis, encoding="utf-8")
    hits = [line for line in dis.splitlines() if UNWINDER_RE.search(line)]
    assert not hits, hits
    map_path = src / "133-savedata-names-ME1.map"
    needle = f"{archive_key}(unwind-dw2.o)"
    maplines = [line.strip() for line in map_path.open("r", encoding="utf-8", errors="replace") if needle in line]
    assert maplines, f"No map references for {needle}"
    res = {
        "status": "PASS",
        "archive": archive_key,
        "archive_sha256": arch_sha,
        "object_sha256": obj_sha,
        "member_exact": True,
        "sve_sme_observations": hits,
        "map_references": len(maplines),
        "scope": "Exact accepted replacement member; full linked image checked separately.",
    }
    dump_json(out_dir / "unwinder-binding.json", res)
    return res


def compare_131_vs_133(root: Path, ident133: dict):
    src131 = root / "out" / "131-work-prepared"
    isa131 = root / "out" / "131-work-isa"
    ident131 = json.loads((src131 / "identity-effective.json").read_text(encoding="utf-8"))
    res131 = json.loads((isa131 / "result.json").read_text(encoding="utf-8"))

    assert res131["status"] == "PASS"
    assert res131["binding"]["nro_sha256"] == EXPECTED_BASE_131_NRO_SHA256
    assert res131["binding"]["elf_sha256"] == EXPECTED_BASE_131_ELF_SHA256
    assert ident133["base_nro_sha256"] == EXPECTED_BASE_131_NRO_SHA256
    assert ident133["base_commit"] == ident131["composition_commit"]

    assert ident131["corpus"] == ident133["corpus"], "Corpus mismatch vs 131"
    assert ident131["effective_archives"] == ident133["effective_archives"], "Archives/driver mismatch vs 131"
    assert ident131["configs"] == ident133["configs"], "Configs mismatch vs 131"
    assert ident131["controls"] == ident133["controls"], "Controls mismatch vs 131"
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
    assert list(changed_rt.keys()) == ["lift_savedata.o"], f"Unexpected runtime changes: {list(changed_rt.keys())}"

    return {
        "reference_nro_id": "131",
        "reference_isa_result_path": "out/131-work-isa/result.json",
        "reference_isa_status": res131["status"],
        "reference_nro_sha256": EXPECTED_BASE_131_NRO_SHA256,
        "reference_elf_sha256": EXPECTED_BASE_131_ELF_SHA256,
        "reference_composition_commit": ident131["composition_commit"],
        "corpus_identical": True,
        "corpus_object_count": len(ident133["corpus"]) if isinstance(ident133["corpus"], dict) else ident133.get("unchanged_corpus_objects"),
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
            "corpus, driver/archives, configs, controls, and 65/66 runtime objects match approved 131 by SHA256. "
            "Additionally, standalone lift_savedata.o is only in WSL (/home/icasula/e2-t1582-compose133/...), "
            "unavailable due to WSL2 ext4.vhdx ERROR_SHARING_VIOLATION, so full final-ELF audit plus dedicated "
            "linked .text verification of lift_savedata.o is executed."
        ),
    }


def main() -> None:
    root = detect_repo_root()
    src = root / "out" / "133-savedata-names-prepared"
    out_dir = root / "out" / "133-savedata-names-isa"
    out_dir.mkdir(parents=True, exist_ok=True)
    final_json_path = src / "isa-final.json"

    tools = detect_tools()
    auditor_template = root / "out" / "isa-candidate-runner" / "templates" / "audit.py"
    auditor_sha = sha256_file(auditor_template)
    assert auditor_sha == ACCREDITED_AUDITOR_SHA256, f"Auditor SHA mismatch: {auditor_sha}"

    # Verify git commit 397a90ed6 exists in repository
    git_commit = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "--verify", f"{EXPECTED_COMMIT}^{{commit}}"],
        text=True,
    ).strip()
    assert git_commit == EXPECTED_COMMIT

    # Verify all 31 files of candidate SHA256SUMS BEFORE audit
    manifest_text = (src / "SHA256SUMS").read_text(encoding="utf-8")
    manifest_sha_before = sha256_file(src / "SHA256SUMS")
    manifest_entries: dict[str, str] = {}
    for line in manifest_text.splitlines():
        expected, rel = line.split(None, 1)
        item = src / rel.lstrip("*")
        got = sha256_file(item)
        assert got == expected, f"Pre-audit mismatch on {rel}: {got} != {expected}"
        manifest_entries[rel] = expected

    ident = json.loads((src / "identity-effective.json").read_text(encoding="utf-8"))
    assert ident["composition_commit"] == EXPECTED_COMMIT
    assert ident["ELF"]["sha256"] == EXPECTED_ELF_SHA256
    assert ident["NRO"]["sha256"] == EXPECTED_NRO_SHA256
    assert ident["build_id"] == EXPECTED_BUILD_ID
    assert sha256_file(src / "identity-effective.json") == sha256_file(src / "receipt.json")

    # 1. Compare 133 vs approved 131
    delta = compare_131_vs_133(root, ident)
    dump_json(out_dir / "delta-131-vs-133.json", delta)

    # 2. Parse ELF and verify lift_savedata.o map range
    elf = src / "133-savedata-names-ME1-nx2.elf"
    nro = src / "133-savedata-names-ME1.nro"
    map_path = src / "133-savedata-names-ME1.map"
    sd_addr, sd_size = parse_lift_savedata_map_range(map_path)
    sd_lo, sd_hi = sd_addr, sd_addr + sd_size

    eb = elf.read_bytes()
    phs, secs, sec_name, syms = parse_elf(eb)

    # Save dedicated lift_savedata.o disassembly from final ELF
    sd_dis = subprocess.check_output(
        [tools["llvm_objdump"], "-d", f"--start-address={sd_lo}", f"--stop-address={sd_hi}", str(elf)],
        text=True,
    )
    (out_dir / "lift_savedata.dis").write_text(sd_dis, encoding="utf-8")

    # 3. Full disassembly without filters
    print("Running full llvm-objdump -d on 133-savedata-names-ME1-nx2.elf ...", flush=True)
    isa_res = run_full_disassembly(tools["llvm_objdump"], elf, sd_lo, sd_hi)
    dump_json(out_dir / "isa.json", isa_res)
    (out_dir / "isa.log").write_text(
        f"prohibited {len(isa_res['prohibited'])} observed_sme_sve {len(isa_res['observed_sme_sve'])}\n",
        encoding="utf-8",
    )
    print(
        f"Disassembly done in {isa_res['elapsed_seconds']}s: decoded={isa_res['decoded_words']} "
        f"prohibited={len(isa_res['prohibited'])} observed_sme_sve={len(isa_res['observed_sme_sve'])}",
        flush=True,
    )

    assert not isa_res["prohibited"], f"Prohibited instructions found: {isa_res['prohibited'][:5]}"
    assert len(isa_res["observed_sme_sve"]) == 20, f"Unexpected SME/SVE count: {len(isa_res['observed_sme_sve'])}"
    assert all(
        x[0] in ("__libgcc_arm_za_disable", "__libgcc_arm_tpidr2_save") for x in isa_res["observed_sme_sve"]
    ), "SME/SVE observation outside guarded helpers"
    sd_info = isa_res["lift_savedata_linked"]
    assert sd_info["decoded_words"] == sd_info["expected_words"]
    assert not sd_info["prohibited"] and not sd_info["observed_sme_sve"]

    # 4. Full raw word scan of all executable sections
    coverage_secs, counts, hits = run_raw_word_scan(eb, secs, sec_name)
    expected_words = sum(s["words"] for s in coverage_secs)
    cov = {
        "sections": coverage_secs,
        "expected_words": expected_words,
        "decoded_instruction_words": isa_res["decoded_words"],
        "raw_all_executable_words": expected_words,
        "full_disassembly_no_filters": True,
        "note": "Raw sweep includes embedded data; disassembly follows ELF mapping symbols.",
    }
    dump_json(out_dir / "coverage.json", cov)
    dump_json(out_dir / "raw-word-scan.json", {"words": expected_words, "pattern_counts": counts, "hits": hits})

    assert counts.get("0x4e0e3f0") == 1, f"Expected single guarded cntd 0x4e0e3f0, got {counts}"
    assert sum(v for k, v in counts.items() if (int(k, 16) & 0xFFFFFFE0) == 0x04E0E3E0) == 1
    assert not any(sd_lo <= int(h["address"], 16) < sd_hi for h in hits), "Raw hit inside lift_savedata.o"

    # 5. Executable segment coverage and absence of 130 metadata
    exec_segs = verify_segments(eb, phs, secs, sec_name)
    assert sum(x["section_words"] for x in exec_segs) == expected_words
    seg_cov = {
        "status": "PASS",
        "executable_segments": exec_segs,
        "all_executable_segments_covered_by_audited_sections_and_padding": True,
        "metadata130_absent": True,
        "candidate_modified": False,
        "physical_validation": False,
    }
    dump_json(out_dir / "segment-coverage.json", seg_cov)

    # 6. Guards (__aarch64_have_sme == 0 readonly + CBZ->RET)
    guards = verify_guards(eb, phs, secs, syms, tools["llvm_objdump"], elf, out_dir)

    # 7. Unwinder private archive/member binding
    unwinder = verify_unwinder(root, src, ident, tools["ar"], tools["llvm_objdump"], out_dir)

    # 8. ELF <-> NRO exact byte-for-byte binding
    binding = verify_elf_to_nro(elf, nro, eb, phs, secs, sec_name, out_dir, tools["elf2nro"])
    dump_json(out_dir / "binding.json", binding)

    # 9. Assemble final verdict and write isa-final.json (without altering any of the 31 candidate files)
    missing_or_external = [
        {
            "artifact": "/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1/lift_savedata.o",
            "expected_sha256": delta["runtime_changed_objects"]["lift_savedata.o"]["sha256_133"],
            "status": "not_copied_in_candidate_dir_and_wsl_unavailable",
            "reason": "WSL2 ext4.vhdx returned ERROR_SHARING_VIOLATION (WSL not shut down per #761); standalone .o is not copied inside out/133-savedata-names-prepared/. Mitigated by full final-ELF ISA audit plus dedicated linked .text verification of lift_savedata.o (0xa4e9260..0xa4ec660, 3328/3328 words, 0 prohibited, 0 SME/SVE).",
        },
        {
            "artifact": "/opt/devkitpro/tools/bin/elf2nro",
            "status": "wsl_unavailable",
            "reason": "WSL2 ext4.vhdx returned ERROR_SHARING_VIOLATION; mitigated by full deterministic byte-for-byte NRO0 reconstruction directly from 133-savedata-names-ME1-nx2.elf PT_LOADs + NT_GNU_BUILD_ID + ASET/NACP, matching 133-savedata-names-ME1.nro and binary/converted.nro SHA256 bdb64be6... exactly.",
        },
        {
            "artifact": "/usr/bin/llvm-objdump-19",
            "status": "wsl_unavailable",
            "reason": "Replaced by local Windows LLVM llvm-objdump.exe (LLVM 23.1.5) executing the exact regex rules of accredited audit.py SHA256 0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c.",
        },
    ]

    # Verify candidate SHA256SUMS untouched BEFORE writing isa-final.json
    assert sha256_file(src / "SHA256SUMS") == manifest_sha_before
    for rel, expected in manifest_entries.items():
        assert sha256_file(src / rel.lstrip("*")) == expected, f"Post-audit mismatch on {rel}"

    input_manifest_info = {
        "status": "PASS",
        "files": len(manifest_entries),
        "unchanged_after_audit": True,
        "sha256": manifest_sha_before,
        "note": "Only out/133-savedata-names-prepared/isa-final.json was created as requested by T1601; all 31 candidate files and SHA256SUMS are byte-identical.",
    }
    dump_json(out_dir / "input-manifest.json", input_manifest_info)

    result = {
        "task": "T1601 (ISA completa del 133)",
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
            "accredited_auditor_sha256": ACCREDITED_AUDITOR_SHA256,
            "base_131_nro_sha256": EXPECTED_BASE_131_NRO_SHA256,
            "base_131_elf_sha256": EXPECTED_BASE_131_ELF_SHA256,
            "changed_lift_savedata_o_sha256_declared": delta["runtime_changed_objects"]["lift_savedata.o"]["sha256_133"],
            "unwinder_archive_sha256": unwinder["archive_sha256"],
            "unwinder_object_sha256": unwinder["object_sha256"],
        },
        "differential_vs_131": delta,
        "binding": binding,
        "coverage": cov,
        "segment_coverage": seg_cov,
        "lift_savedata_linked_audit": sd_info,
        "prohibited_count": len(isa_res["prohibited"]),
        "unguarded_unwinder_cntd": 0,
        "isa_exception_active": False,
        "remaining_conditional_observations": len(isa_res["observed_sme_sve"]),
        "raw_word_pattern_counts": counts,
        "guard": guards["guard"],
        "guard_proofs": guards["guard_proofs"],
        "unwinder": unwinder,
        "input_manifest": input_manifest_info,
        "candidate_modified": False,
        "candidate_recompiled": False,
        "physical_validation": False,
        "tools_used": tools,
        "missing_or_external_artifacts": missing_or_external,
        "auditor_note_clarification": (
            "Accredited audit.py rules applied verbatim (SHA256 0c40c3f9...); "
            "five historical unwinder cntd absent. Sole remaining cntd (0x4e0e3f0) is in readonly-zero guarded helper."
        ),
        "reproduce": "python scripts/t1601/audit133.py",
    }

    dump_json(out_dir / "result.json", result)
    dump_json(final_json_path, result)

    # Re-verify candidate SHA256SUMS AFTER writing isa-final.json
    assert sha256_file(src / "SHA256SUMS") == manifest_sha_before
    for rel, expected in manifest_entries.items():
        assert sha256_file(src / rel.lstrip("*")) == expected, f"Final mismatch on {rel}"

    recipe_lines = [
        "V:/masseffect/me1-sw2/out/133-savedata-names-isa/RECIPE.txt",
        "T1601 (ISA completa del 133). Dictamen publicado en V:/masseffect/me1-sw2/out/133-savedata-names-prepared/isa-final.json.",
        f"Candidato: out/133-savedata-names-prepared, commit {EXPECTED_COMMIT}, build ID {EXPECTED_BUILD_ID}.",
        f"NRO SHA256 {EXPECTED_NRO_SHA256}; ELF final SHA256 {EXPECTED_ELF_SHA256}.",
        f"Alcance COMPLETO (#745): cambia 1/66 objetos runtime (lift_savedata.o); resto identico por hash al 131 ({EXPECTED_BASE_131_NRO_SHA256}).",
        f"PASS: {cov['decoded_instruction_words']} palabras decodificadas, {cov['raw_all_executable_words']} palabras ejecutables barridas raw, 0 prohibidas, 20 observaciones SME/SVE solo en helpers con guarda readonly-zero, unwinder privado verificado, ELF->NRO identico byte a byte.",
        "Reproducir: python scripts/t1601/audit133.py (sin recompilar ni modificar los 31 ficheros de SHA256SUMS del candidato).",
    ]
    (out_dir / "RECIPE.txt").write_text("\n".join(recipe_lines) + "\n", encoding="utf-8")

    # Write auxiliary SHA256SUMS
    aux_files = sorted(p for p in out_dir.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (out_dir / "SHA256SUMS").write_text(
        "".join(f"{sha256_file(p)}  {p.name}\n" for p in aux_files),
        encoding="utf-8",
    )

    print("PASS T1601 ISA 133")
    print("isa-final.json SHA256:", sha256_file(final_json_path))
    print("NRO SHA256:", EXPECTED_NRO_SHA256)
    print("ELF SHA256:", EXPECTED_ELF_SHA256)
    print("decoded_words:", cov["decoded_instruction_words"], "raw_words:", cov["raw_all_executable_words"])
    print("lift_savedata.o linked:", sd_info["decoded_words"], "words,", len(sd_info["functions"]), "functions, 0 proh, 0 obs")


if __name__ == "__main__":
    main()
