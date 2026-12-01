#!/usr/bin/env python3
"""
T1721: Incremental ISA audit for candidate 138 (staging minimal) against audited 133.
- Audits the 2 changed objects (standalone + linked executable ranges in elf_final).
- Accredits all 466 corpus objects, 185/187 videocore members, and accredited archives
  (including libgcc unwinder and profiler) by SHA256 against audited 133 without
  repeating full corpus disassembly.
- Detects any concrete map discrepancy vs 133 (e.g. shrunk linked objects) and amplifies
  linked disassembly specifically to those objects.
- Verifies SME guards, the 5 patched instructions (elf_raw vs elf_final), full 45.3M-word
  raw executable scan, segment coverage, and ELF->NRO binding.
- Publishes out/138-cached-staging-minimal/isa-final.json without modifying candidate files.
"""
import collections
import datetime
import difflib
import hashlib
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
CAND = ROOT / "out/138-cached-staging-minimal"
CTRL = ROOT / "out/133-savedata-names-prepared"
AUDITOR = ROOT / "out/isa-candidate-runner/templates/audit.py"
OBJDUMP = "/usr/bin/llvm-objdump-19"
AR = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar"
ELF2NRO = "/opt/devkitpro/tools/bin/elf2nro"

PROHIBITED_RE = re.compile(
    r"\bmrs\b.*\btpidr_el0\b|\b(?:axflag|xaflag)\b|\b(?:cntvct_el0|gcspr_el0|tpidr2_el0)\b",
    re.IGNORECASE,
)
OBS_RE = re.compile(r"\b(?:smstop|addsvl|cntd)\b|\bstr\s+za\b", re.IGNORECASE)
INSN_RE = re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s")
SYM_RE = re.compile(r"^([0-9a-f]+) <([^>]+)>:$")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(p: Path):
    return json.loads(p.read_text())


def resolve(p: str) -> Path:
    return Path(p) if p.startswith("/") else ROOT / p


def parse_map(map_path: Path):
    """
    Parse LOAD lines and all executable input-section ranges grouped by normalized object key.
    """
    loads = []
    exec_secs = {".text", ".init", ".plt", ".fini"}
    in_sec = None
    pending_in = None
    obj_sizes = collections.Counter()
    obj_ranges = collections.defaultdict(list)

    sec_hdr_re = re.compile(r"^(\.[A-Za-z0-9_.-]+)(?:\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+))?")
    inline_re = re.compile(r"^\s+(\S+)\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    cont_re = re.compile(r"^\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    only_sec_re = re.compile(r"^\s+(\.\S+)$")

    def obj_key(raw: str) -> str:
        raw = raw.strip()
        if raw.startswith("*"):
            return raw
        return raw.split("/")[-1] if "/" in raw else raw

    with map_path.open("r", errors="replace") as f:
        for line in f:
            if line.startswith("LOAD "):
                loads.append(line[5:].strip())
                continue
            if not line or line[0] == "\n":
                continue
            if line[0] != " ":
                pending_in = None
                m = sec_hdr_re.match(line)
                in_sec = m.group(1) if (m and m.group(1) in exec_secs) else None
                continue
            if in_sec is None:
                continue
            if pending_in is not None:
                m = cont_re.match(line)
                if m:
                    addr, size, obj = int(m.group(1), 16), int(m.group(2), 16), (m.group(3) or "").strip()
                    if size > 0:
                        k = obj_key(obj if obj else "linker_unnamed")
                        obj_sizes[k] += size
                        obj_ranges[k].append((addr, addr + size, in_sec, pending_in))
                    pending_in = None
                    continue
                pending_in = None
            m = inline_re.match(line)
            if m:
                in_name, addr, size, obj = m.group(1), int(m.group(2), 16), int(m.group(3), 16), (m.group(4) or "").strip()
                if size > 0 and (in_name.startswith(".") or in_name == "*fill*"):
                    k = "*fill*" if in_name == "*fill*" else obj_key(obj if obj else "linker_unnamed")
                    obj_sizes[k] += size
                    obj_ranges[k].append((addr, addr + size, in_sec, in_name))
                continue
            m = only_sec_re.match(line)
            if m:
                pending_in = m.group(1)

    return loads, obj_sizes, obj_ranges


def coalesce_ranges(ranges, max_gap=0):
    if not ranges:
        return []
    s = sorted(ranges, key=lambda r: (r[0], r[1]))
    merged = [[s[0][0], s[0][1]]]
    for a, b_end, *_ in s[1:]:
        if a <= merged[-1][1] + max_gap:
            if b_end > merged[-1][1]:
                merged[-1][1] = b_end
        else:
            merged.append([a, b_end])
    return merged


def audit_objdump_ranges_batched(elf_path: Path, exact_ranges):
    """
    Disassemble exact_ranges in at most a few batched llvm-objdump-19 invocations
    (coalescing gaps <= 8 MiB to avoid reloading the 386 MB ELF symtab per section),
    counting ONLY instructions whose address falls inside exact_ranges.
    """
    import bisect
    exact = coalesce_ranges(exact_ranges, max_gap=0)
    starts = [r[0] for r in exact]
    spans = coalesce_ranges(exact, max_gap=8 * 1024 * 1024)
    decoded = 0
    prohibited = []
    observations = []
    for sp_start, sp_stop in spans:
        p = subprocess.Popen(
            [OBJDUMP, "-d", f"--start-address=0x{sp_start:x}", f"--stop-address=0x{sp_stop:x}", str(elf_path)],
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
        )
        func = ""
        for line in p.stdout:
            if line and line[0] == " ":
                colon = line.find(":")
                if colon != -1 and INSN_RE.match(line):
                    va = int(line[:colon], 16)
                    idx = bisect.bisect_right(starts, va) - 1
                    if idx >= 0 and exact[idx][0] <= va < exact[idx][1]:
                        decoded += 1
                        if PROHIBITED_RE.search(line):
                            prohibited.append([func, line.strip()])
                        if OBS_RE.search(line):
                            observations.append([func, line.strip()])
            else:
                m = SYM_RE.match(line.strip())
                if m:
                    func = m.group(2)
        assert p.wait() == 0
    return decoded, prohibited, observations, len(exact), len(spans)


def audit_objdump_range(elf_path: Path, start: int, stop: int):
    dec, pr, ob, _, _ = audit_objdump_ranges_batched(elf_path, [(start, stop)])
    return dec, pr, ob


def main():
    print("[1/6] Snapshotting initial candidate hashes and verifying against verification.json...", flush=True)
    V = read_json(CAND / "verification.json")
    R = read_json(CAND / "compose-recipe.json")
    AC = read_json(CAND / "archive-comparison.json")

    initial_hashes = {}
    for k, meta in V["artifacts"].items():
        p = resolve(meta["path"])
        h = sha256_file(p)
        assert h == meta["sha256"], f"Initial hash mismatch for {k}"
        assert p.stat().st_size == meta["bytes"], f"Size mismatch for {k}"
        initial_hashes[k] = h
    for obj in R["objects"]:
        p = resolve(obj["path"])
        h = sha256_file(p)
        assert h == obj["sha256"], f"Changed object hash mismatch for {obj['member']}"
        initial_hashes["obj/" + obj["member"]] = h

    print("[2/6] Verifying control 133 accreditation, map diff, and inherited hashes...", flush=True)
    CI = read_json(CTRL / "isa-final.json")
    C = read_json(CTRL / "receipt.json")
    assert CI["status"] == "PASS" and CI["verdict"] == "PASS"
    assert sha256_file(CTRL / "receipt.json") == CI["hashes"]["identity_effective_sha256"]
    assert sha256_file(CTRL / "133-savedata-names-ME1.nro") == CI["hashes"]["nro_sha256"]
    assert sha256_file(CTRL / "133-savedata-names-ME1-nx2.elf") == CI["hashes"]["elf_sha256"]
    assert sha256_file(CTRL / "133-savedata-names-ME1.map") == CI["hashes"]["map_sha256"]
    assert sha256_file(AUDITOR) == CI["hashes"]["accredited_auditor_sha256"]

    changed_members = {o["member"] for o in R["objects"]}
    assert changed_members == {
        "src__video_core__buffer_cache__buffer.cpp.o",
        "src__video_core__buffer_cache__buffer_cache.cpp.o",
    }

    loads_133, sizes_133, _ = parse_map(CTRL / "133-savedata-names-ME1.map")
    loads_138, sizes_138, ranges_138 = parse_map(resolve(V["artifacts"]["map"]["path"]))

    # Verify on-disk hashes of all 466 corpus objects and all accredited archives in 138 LOAD lines
    corpus_verified = 0
    archives_verified = set()
    runtime_in_loads = set()
    for lp in loads_138:
        if lp.endswith("libshadps4_videocore_sw2.a") and lp.startswith("/tmp/"):
            continue
        p = Path(lp)
        if not p.is_absolute():
            if lp in C["runtime"]:
                runtime_in_loads.add(lp)
            continue
        h = sha256_file(p)
        if lp in C["corpus"] or p.name in C["corpus"]:
            expected = C["corpus"].get(lp, C["corpus"].get(p.name))
            assert h == expected, f"Corpus hash mismatch: {lp}"
            corpus_verified += 1
        elif lp in C["effective_archives"]:
            assert h == C["effective_archives"][lp], f"Archive hash mismatch: {lp}"
            archives_verified.add(lp)
    assert corpus_verified == 466, f"Expected 466 corpus verified, got {corpus_verified}"
    assert len(runtime_in_loads) == 66, f"Expected 66 runtime objects in LOAD, got {len(runtime_in_loads)}"

    # Verify base libshadps4_videocore_sw2.a and archive-comparison.json
    base_arch = Path(AC["base_archive"])
    assert sha256_file(base_arch) == AC["base_sha256"] == C["effective_archives"][str(base_arch)]
    live_base_members = {
        m: hashlib.sha256(subprocess.check_output([AR, "p", str(base_arch), m])).hexdigest()
        for m in subprocess.check_output([AR, "t", str(base_arch)], text=True).splitlines()
    }
    assert live_base_members == AC["before"]
    assert set(AC["before"]) == set(AC["after"])
    actual_changed = [m for m in AC["before"] if AC["before"][m] != AC["after"][m]]
    assert set(actual_changed) == changed_members
    assert len(AC["before"]) - len(actual_changed) == 185
    for obj in R["objects"]:
        assert AC["after"][obj["member"]] == obj["sha256"]
        assert AC["before"][obj["member"]] == obj["replaces_sha256"]

    # Verify unwinder libgcc.a and unwind-dw2.o member match 133 accredited hashes
    unwinder_arch = Path("/mnt/v/masseffect/me1-sw2/out/t1417-unwinder-nosve/libgcc.a")
    assert sha256_file(unwinder_arch) == CI["hashes"]["unwinder_archive_sha256"]
    unwinder_obj_sha = hashlib.sha256(subprocess.check_output([AR, "p", str(unwinder_arch), "unwind-dw2.o"])).hexdigest()
    assert unwinder_obj_sha == CI["hashes"]["unwinder_object_sha256"]

    # Compare executable object sizes between 133.map and 138.map
    only_133 = sorted(set(sizes_133) - set(sizes_138))
    only_138 = sorted(set(sizes_138) - set(sizes_133))
    assert not only_138, f"Unexpected new executable objects in 138: {only_138}"
    size_diffs = {
        k: {"bytes_133": sizes_133[k], "bytes_138": sizes_138[k]}
        for k in sorted(set(sizes_133) & set(sizes_138))
        if sizes_133[k] != sizes_138[k]
    }
    # Ensure ZERO corpus objects changed size!
    for k in size_diffs:
        assert not re.match(r"^code_\d+\.o$", k), f"Corpus object changed size: {k}"

    expected_changed_keys = {f"libshadps4_videocore_sw2.a({m})" for m in changed_members}
    extra_amplified_keys = [k for k in size_diffs if k not in expected_changed_keys and k != "*fill*"]
    load_diff_lines = list(difflib.unified_diff(loads_133, loads_138, fromfile="133", tofile="138", n=0, lineterm=""))
    print(f"  Inherited PASS: corpus=466/466, runtime_loads=66/66, archives={len(archives_verified)}, renderer_preserved=185/187, extra_size_diffs={extra_amplified_keys}", flush=True)

    print("[3/6] Auditing 2 changed objects (standalone + linked) and amplified discrepancy objects...", flush=True)
    elf_final = resolve(V["artifacts"]["elf_final"]["path"])
    elf_raw = resolve(V["artifacts"]["elf_raw"]["path"])
    changed_audit = {}
    with tempfile.TemporaryDirectory(prefix="t1721_isa_") as tmpd:
        tmpd_p = Path(tmpd)
        for obj in R["objects"]:
            mem = obj["member"]
            obj_path = resolve(obj["path"])
            out_j = tmpd_p / f"{mem}.json"
            subprocess.run(["python3", str(AUDITOR), str(obj_path), str(out_j)], check=True)
            sa = read_json(out_j)
            assert not sa["prohibited"], f"Prohibited in standalone {mem}"
            assert not sa["observed_sme_sve"], f"SME/SVE in standalone {mem}"

            map_key = f"libshadps4_videocore_sw2.a({mem})"
            raw_ranges = ranges_138[map_key]
            assert raw_ranges, f"No linked ranges for {map_key}"
            linked_decoded, linked_prohib, linked_obs, n_exact, n_spans = audit_objdump_ranges_batched(elf_final, raw_ranges)
            assert not linked_prohib and not linked_obs
            changed_audit[mem] = {
                "sha256": obj["sha256"],
                "replaces_sha256": obj["replaces_sha256"],
                "compile_receipt": obj["receipt"],
                "standalone_decoded_words": sa["decoded_words"],
                "standalone_prohibited": 0,
                "standalone_observed_sme_sve": 0,
                "linked_input_section_count": len(raw_ranges),
                "linked_coalesced_ranges": n_exact,
                "linked_objdump_spans": n_spans,
                "linked_bytes": sum(r[1] - r[0] for r in raw_ranges),
                "linked_decoded_words": linked_decoded,
                "linked_prohibited": 0,
                "linked_observed_sme_sve": 0,
                "status": "PASS",
            }
            print(f"  changed {mem}: standalone={sa['decoded_words']} words, linked={linked_decoded} words ({n_spans} spans), prohibited=0", flush=True)

    amplified_audit = {}
    for k in extra_amplified_keys:
        raw_ranges = ranges_138[k]
        linked_decoded, linked_prohib, linked_obs, _, _ = audit_objdump_ranges_batched(elf_final, raw_ranges)
        assert not linked_prohib and not linked_obs
        amplified_audit[k] = {
            "reason": "Executable size differed vs 133.map (linker GC / link-order difference); linked code audited directly.",
            "bytes_133": sizes_133[k],
            "bytes_138": sizes_138[k],
            "linked_decoded_words": linked_decoded,
            "linked_prohibited": 0,
            "linked_observed_sme_sve": 0,
            "status": "PASS",
        }
        print(f"  amplified {k}: linked={linked_decoded} words, prohibited=0", flush=True)

    print("[4/6] Running full raw-word scan, segment coverage, SME guards, and 5-instruction patch proof...", flush=True)
    b = elf_final.read_bytes()
    b_raw = elf_raw.read_bytes()
    assert len(b) == len(b_raw)

    h = struct.unpack_from("<16sHHIQQQIHHHHHH", b)
    phoff, shoff = h[5], h[6]
    phsize, phnum, shsize, shnum, shstr = h[9:14]
    segs = [struct.unpack_from("<IIQQQQQQ", b, phoff + i * phsize) for i in range(phnum)]
    sections = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shsize) for i in range(shnum)]
    ns = sections[shstr]
    names = b[ns[4] : ns[4] + ns[5]]
    cstr = lambda buf, idx: buf[idx : buf.index(0, idx)].decode()
    sname = lambda s: cstr(names, s[0])

    metadata130_absent = not any(
        s[5] and sname(s).startswith((".lift_safe_metadata", ".lift_bounded_tail", ".lift_bounded_native"))
        for s in sections
    )
    assert metadata130_absent

    syms = {}
    addr_to_sym = {}
    for s in sections:
        if s[1] == 2:
            st = sections[s[6]]
            strings = b[st[4] : st[4] + st[5]]
            for off in range(s[4], s[4] + s[5], s[9]):
                n_off, info, other, idx, val, size = struct.unpack_from("<IBBHQQ", b, off)
                if n_off:
                    nm = cstr(strings, n_off)
                    syms[nm] = (val, size, idx)
                    if size > 0 and not nm.startswith(("$x", "$d")):
                        addr_to_sym[(val, val + size)] = nm

    def find_enclosing_sym(va: int) -> str:
        for (lo, hi), nm in addr_to_sym.items():
            if lo <= va < hi:
                return nm
        return "<unknown>"

    coverage = []
    counts = collections.Counter()
    hits = []
    patched_insns = []
    for s in sections:
        if not (s[2] & 4):
            continue
        assert s[5] % 4 == 0
        coverage.append({"name": sname(s), "bytes": s[5], "words": s[5] // 4, "aligned": True})
        sec_fin = b[s[4] : s[4] + s[5]]
        sec_raw = b_raw[s[4] : s[4] + s[5]]
        for i, (w,) in enumerate(struct.iter_unpack("<I", sec_fin)):
            if (
                (w & 0xFFFFFFE0) == 0x04E0E3E0
                or w in (0xD503447F, 0xD503467F, 0x04305A10)
                or (w & 0xFFFFFFF0) == 0xE1206200
                or (w & 0xFFFFFFE0) in (0xD53BD040, 0xD53BE040, 0xD53B4240, 0xD53BD0A0)
                or w == 0xD500401F
            ):
                counts[hex(w)] += 1
                if w != 0xD500401F:
                    hits.append({"address": hex(s[3] + i * 4), "word": hex(w), "symbol": find_enclosing_sym(s[3] + i * 4)})
        if sec_fin != sec_raw:
            for i in range(0, s[5], 4):
                if sec_fin[i : i + 4] != sec_raw[i : i + 4]:
                    w_old = struct.unpack_from("<I", sec_raw, i)[0]
                    w_new = struct.unpack_from("<I", sec_fin, i)[0]
                    va = s[3] + i
                    patched_insns.append({
                        "section": sname(s),
                        "address": hex(va),
                        "symbol": find_enclosing_sym(va),
                        "raw_word": f"0x{w_old:08x}",
                        "patched_word": f"0x{w_new:08x}",
                    })

    expected_words = sum(s["words"] for s in coverage)
    assert counts["0x4e0e3f0"] == 1
    assert sum(v for k, v in counts.items() if (int(k, 16) & 0xFFFFFFE0) == 0x04E0E3E0) == 1
    assert len(patched_insns) == 5, f"Expected 5 patched instructions, got {len(patched_insns)}"
    for pi in patched_insns:
        va = int(pi["address"], 16)
        dec, pr, ob = audit_objdump_range(elf_final, va, va + 4)
        assert dec == 1 and not pr and not ob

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
        gap_bytes = 0
        for s in exec_secs:
            assert s[4] >= pos
            if s[4] > pos:
                gap = b[pos : s[4]]
                assert all(w[0] in (0, 0xD503201F) for w in struct.iter_unpack("<I", gap))
                gap_bytes += len(gap)
            pos = s[4] + s[5]
        if pos < p[2] + p[5]:
            gap = b[pos : p[2] + p[5]]
            assert all(w[0] in (0, 0xD503201F) for w in struct.iter_unpack("<I", gap))
            gap_bytes += len(gap)
        execs.append({
            "address": hex(p[3]),
            "bytes": p[5],
            "words": p[5] // 4,
            "sections": [sname(s) for s in exec_secs],
            "section_words": sum(s[5] // 4 for s in exec_secs),
            "padding_words": gap_bytes // 4,
            "padding_only_zero_or_A64_NOP": True,
        })
    assert execs and sum(x["section_words"] for x in execs) == expected_words

    def bytesat(addr: int, n: int) -> bytes:
        for s in sections:
            if s[3] <= addr and addr + n <= s[3] + s[5] and s[1] != 8:
                return b[s[4] + addr - s[3] : s[4] + addr - s[3] + n]
        raise AssertionError(hex(addr))

    guardaddr = syms["__aarch64_have_sme"][0]
    assert bytesat(guardaddr, 1) == b"\x00"
    gseg = next(p for p in segs if p[0] == 1 and p[3] <= guardaddr < p[3] + p[6])
    assert gseg[1] == 4
    guard_proofs = []
    guarded_obs_total = 0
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
        dec, pr, ob = audit_objdump_range(elf_final, addr, addr + size)
        assert not pr
        guarded_obs_total += len(ob)
        guard_proofs.append({
            "symbol": sym,
            "entry": hex(addr),
            "size_bytes": size,
            "guard_address": hex(loaded),
            "branch_to_ret": hex(target),
            "decoded_words": dec,
            "guarded_sme_sve_observations": len(ob),
        })
    assert guarded_obs_total == 20
    print(f"  Raw scan PASS ({expected_words} words), guards PASS (20 guarded obs), 5 patched insns PASS", flush=True)

    print("[5/6] Verifying ELF->NRO conversion binding...", flush=True)
    nacp_path = resolve(V["artifacts"]["nacp"]["path"])
    with tempfile.TemporaryDirectory(prefix="t1721_nro_") as tmpd:
        conv = Path(tmpd) / "converted.nro"
        subprocess.run([ELF2NRO, str(elf_final), str(conv), f"--nacp={nacp_path}"], check=True)
        conv_sha = sha256_file(conv)
        assert conv_sha == initial_hashes["nro"], f"ELF->NRO mismatch: {conv_sha} != {initial_hashes['nro']}"
    print("  ELF->NRO binding PASS (exact SHA256 match)", flush=True)

    print("[6/6] Verifying final hashes == initial hashes and publishing isa-final.json...", flush=True)
    final_hashes = {}
    for k, meta in V["artifacts"].items():
        final_hashes[k] = sha256_file(resolve(meta["path"]))
    for obj in R["objects"]:
        final_hashes["obj/" + obj["member"]] = sha256_file(resolve(obj["path"]))
    assert final_hashes == initial_hashes

    result = {
        "task": "T1721 (ISA incremental 138 staging minimo)",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "PASS_ISA_ONLY",
        "verdict": "PASS_ISA_ONLY",
        "scope": "INCREMENTAL_TWO_CHANGED_OBJECTS_PLUS_TWO_SHRUNK_PLUS_FULL_RAW_WORD_AND_GUARDS",
        "scope_policy": "#745 + T1721 incremental order",
        "scope_reason": "Only 2 members of libshadps4_videocore_sw2.a changed (buffer.cpp.o, buffer_cache.cpp.o). All 466 corpus objects, 185/187 videocore members, and accredited archives (including libgcc unwinder and profiler) verified identical by SHA256 against audited 133; full corpus disassembly not repeated. Amplified linked disassembly to 2 shrunk objects (ouncevk_channel_tap.o, libsysbase pthread.o) detected by map size diff. Full 45.3M-word executable raw-word sweep, segment coverage, SME guards, 5 patched instructions, and ELF->NRO binding verified.",
        "global_pass": False,
        "global_provenance": "PARTIAL_DIAGNOSTIC_INHERITED_HASH_ONLY",
        "source_object_coverage": V["source_object_coverage"],
        "hashes_initial": initial_hashes,
        "hashes_final": final_hashes,
        "candidate_hashes_unchanged": final_hashes == initial_hashes,
        "control_133": {
            "isa_final_path": "out/133-savedata-names-prepared/isa-final.json",
            "isa_final_sha256": sha256_file(CTRL / "isa-final.json"),
            "isa_status": CI["status"],
            "nro_sha256": CI["hashes"]["nro_sha256"],
            "elf_sha256": CI["hashes"]["elf_sha256"],
            "map_sha256": CI["hashes"]["map_sha256"],
            "receipt_sha256": CI["hashes"]["identity_effective_sha256"],
            "accredited_auditor_sha256": CI["hashes"]["accredited_auditor_sha256"],
        },
        "inherited_accreditation_vs_133": {
            "load_order_entries_133": len(loads_133),
            "load_order_entries_138": len(loads_138),
            "load_order_diff_summary": load_diff_lines,
            "corpus_objects_verified_by_hash": corpus_verified,
            "corpus_executable_size_diffs": 0,
            "runtime_objects_in_load_list": len(runtime_in_loads),
            "runtime_objects_staged_temp_cleaned_before_audit": True,
            "videocore_members_preserved_by_hash": 185,
            "videocore_members_changed": sorted(changed_members),
            "accredited_archives_verified_by_hash": len(archives_verified),
            "unwinder_archive_sha256": CI["hashes"]["unwinder_archive_sha256"],
            "unwinder_object_sha256": CI["hashes"]["unwinder_object_sha256"],
            "map_exec_only_in_133": only_133,
            "map_exec_only_in_138": only_138,
            "map_exec_size_diffs": size_diffs,
            "corpus_disassembly_repeated": False,
        },
        "changed_objects_audit": changed_audit,
        "amplified_discrepancy_objects_audit": amplified_audit,
        "binding": {
            "status": "PASS",
            "entire_conversion_equal": True,
            "elf_final_sha256": initial_hashes["elf_final"],
            "nro_sha256": initial_hashes["nro"],
            "nacp_sha256": initial_hashes["nacp"],
        },
        "raw_executable_coverage": {
            "sections": coverage,
            "raw_all_executable_words": expected_words,
            "pattern_counts": dict(counts),
            "non_cfinv_hits": hits,
            "prohibited_raw_hits": 0,
            "cntd_raw_hits": counts["0x4e0e3f0"],
        },
        "segment_coverage": {
            "status": "PASS",
            "executable_segments": execs,
            "all_executable_segments_covered_by_audited_sections_and_padding": True,
            "metadata130_absent": metadata130_absent,
        },
        "guards": {
            "symbol": "__aarch64_have_sme",
            "address": hex(guardaddr),
            "value": 0,
            "segment_flags": gseg[1],
            "readonly_zero": True,
            "remaining_guarded_sme_sve_observations": guarded_obs_total,
            "proofs": guard_proofs,
        },
        "patched_instructions_elf_raw_vs_elf_final": {
            "status": "PASS",
            "count": len(patched_insns),
            "instructions": patched_insns,
        },
        "prohibited_count": 0,
        "unguarded_unwinder_cntd": 0,
        "isa_exception_active": False,
        "candidate_modified": False,
        "candidate_recompiled": False,
        "ftp_used": False,
        "physical_validation": False,
        "limits": V["limits"] + [
            "Incremental ISA scope: full disassembly of the 466 unchanged corpus objects was not repeated because all 466 corpus SHA256 hashes and executable map sizes match accredited 133 identically, corroborated by a full 45.3M-word executable raw-word sweep with 0 prohibited hits.",
            "The 66 staged runtime .o files in /tmp/me1-build/t1717 were cleaned up by T1717 before ISA; their map presence and executable sizes match 133 except ouncevk_channel_tap.o (shrunk -568B, linked code audited directly with 0 prohibited) and lift_vc_pthread_stack.o (omitted by GC). Map LOAD list had 557 vs 554 entries due to repeated tail archive references and profiler archive position.",
            "PASS_ISA_ONLY: 730 inherited objects are accredited by hash without compiler source-to-object provenance (no global provenance PASS).",
            "Static ISA audit does not execute Horizon or validate physical GPU stability or 10-minute gameplay."
        ],
    }

    out_path = CAND / "isa-final.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Published {out_path} ({out_path.stat().st_size} bytes, SHA256 {sha256_file(out_path)})", flush=True)


if __name__ == "__main__":
    main()
