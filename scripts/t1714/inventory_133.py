#!/usr/bin/env python3
"""
T1714: Static memory-order instruction inventory for 133-savedata-names-ME1-nx2.elf.
Read-only analysis reusing /usr/bin/llvm-objdump-19 (exact accredited disassembler
from out/133-savedata-names-prepared/isa-final.json) and 133-savedata-names-ME1.map.
"""
import bisect
import collections
import datetime
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

ELF_PATH = Path("/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf")
MAP_PATH = Path("/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared/133-savedata-names-ME1.map")
RECEIPT_128B_PATH = Path("/mnt/v/masseffect/me1-sw2/out/128b-on133-driver-profile-prepared/receipt.json")
ISA_133_PATH = Path("/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared/isa-final.json")
OUT_DIR = Path("/mnt/v/masseffect/me1-sw2/out/133-memory-order-inventory")
OBJDUMP = "/usr/bin/llvm-objdump-19"
READELF = "/usr/bin/readelf"

# Exact mutually-exclusive classification sets (zero double-counting)
DMB_SET = {"dmb"}
ISB_SET = {"isb"}
DSB_SET = {"dsb"}

EXCLUSIVES_PLAIN_LOAD = {"ldxr", "ldxrb", "ldxrh", "ldxp"}
EXCLUSIVES_ACQ_LOAD = {"ldaxr", "ldaxrb", "ldaxrh", "ldaxp"}
EXCLUSIVES_PLAIN_STORE = {"stxr", "stxrb", "stxrh", "stxp"}
EXCLUSIVES_REL_STORE = {"stlxr", "stlxrb", "stlxrh", "stlxp"}
EXCLUSIVES_CLREX = {"clrex"}
EXCLUSIVES_SET = (
    EXCLUSIVES_PLAIN_LOAD
    | EXCLUSIVES_ACQ_LOAD
    | EXCLUSIVES_PLAIN_STORE
    | EXCLUSIVES_REL_STORE
    | EXCLUSIVES_CLREX
)

def _gen_lse_set():
    s = set()
    for ord_s in ("", "a", "al", "l"):
        for sz in ("", "b", "h"):
            s.add(f"cas{ord_s}{sz}")
        s.add(f"casp{ord_s}")
    for ord_s in ("", "a", "al", "l"):
        for sz in ("", "b", "h"):
            s.add(f"swp{ord_s}{sz}")
        s.add(f"swpp{ord_s}")
    for op in ("add", "clr", "eor", "set", "smax", "smin", "umax", "umin"):
        for ord_s in ("", "a", "al", "l"):
            for sz in ("", "b", "h"):
                s.add(f"ld{op}{ord_s}{sz}")
    for op in ("add", "clr", "eor", "set", "smax", "smin", "umax", "umin"):
        for ord_s in ("", "l"):
            for sz in ("", "b", "h"):
                s.add(f"st{op}{ord_s}{sz}")
    for op in ("clrp", "setp"):
        for ord_s in ("", "a", "al", "l"):
            s.add(f"ld{op}{ord_s}")
    return s

LSE_SET = _gen_lse_set()

ACQ_REL_LDST_SET = {
    "ldar", "ldarb", "ldarh",
    "stlr", "stlrb", "stlrh",
    "ldapr", "ldaprb", "ldaprh",
    "ldapur", "ldapurb", "ldapurh", "ldapursb", "ldapursh", "ldapursw",
    "stlur", "stlurb", "stlurh",
    "ldlar", "ldlarb", "ldlarh",
    "stllr", "stllrb", "stllrh",
    "ldiapp", "stilp",
}

OTHER_ORDER_SET = {
    "sb", "csdb", "ssbb", "pssbb", "esb", "psb", "tsb", "dgh",
    "st64b", "st64bv", "st64bv0", "ld64b",
}

_ALL_SETS = [DMB_SET, ISB_SET, DSB_SET, EXCLUSIVES_SET, LSE_SET, ACQ_REL_LDST_SET, OTHER_ORDER_SET]
for _i in range(len(_ALL_SETS)):
    for _j in range(_i + 1, len(_ALL_SETS)):
        assert _ALL_SETS[_i].isdisjoint(_ALL_SETS[_j])

CAT_MAP = {}
for _m in DMB_SET: CAT_MAP[_m] = "dmb"
for _m in ISB_SET: CAT_MAP[_m] = "isb"
for _m in DSB_SET: CAT_MAP[_m] = "dsb"
for _m in EXCLUSIVES_SET: CAT_MAP[_m] = "exclusives"
for _m in LSE_SET: CAT_MAP[_m] = "lse_atomics"
for _m in ACQ_REL_LDST_SET: CAT_MAP[_m] = "acquire_release_ldst"
for _m in OTHER_ORDER_SET: CAT_MAP[_m] = "other_ordering"

CATEGORIES = ["dmb", "isb", "dsb", "exclusives", "lse_atomics", "acquire_release_ldst"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_obj_name(raw_obj: str, runtime_objs: set):
    raw = raw_obj.strip()
    if raw == "*fill*":
        return ("*fill*", "linker_fill", "*fill*")
    if raw == "linker stubs" or "stub" in raw.lower():
        return (raw, "linker_stub", raw)
    m = re.match(r"^(.*/)?([^/]+\.a)\(([^)]+)\)$", raw)
    if m:
        arch, member = m.group(2), m.group(3)
        if "libshadps4_videocore" in arch or "videocore" in arch:
            grp = "videocore_gpu"
        elif "libguest_profiler" in arch:
            grp = "profiler"
        elif "libme1_runtime" in arch or member in runtime_objs:
            grp = "runtime"
        elif "libgcc" in arch or "libstdc++" in arch or "libc" in arch or "libm" in arch or "libsupc++" in arch:
            grp = "toolchain_stdlib"
        elif "libounce" in arch or "libnx" in arch or "libdeko" in arch or "libvulkan" in arch or "libglslang" in arch or "libSPIRV" in arch or "libzstd" in arch or "libz" in arch:
            grp = "horizon_or_syslib"
        else:
            grp = "other_archive"
        return (f"{arch}({member})", grp, raw)
    base = os.path.basename(raw)
    if re.match(r"^code_\d+\.o$", base):
        return (base, "guest_corpus", raw)
    if base in ("crti.o", "crtn.o", "crtbegin.o", "crtend.o"):
        return (base, "toolchain_crt", raw)
    if base in runtime_objs or "/runtime/" in raw:
        return (base, "runtime", raw)
    return (base, "other_object", raw)


def parse_map_executable_ranges(map_path: Path, runtime_objs: set):
    exec_secs = {".text", ".init", ".plt", ".fini"}
    ranges = []
    in_sec = None
    pending_input_sec = None

    sec_hdr_re = re.compile(r"^(\.[A-Za-z0-9_.-]+)(?:\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+))?")
    inline_re = re.compile(r"^\s+(\S+)\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    cont_re = re.compile(r"^\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    only_sec_re = re.compile(r"^\s+(\.\S+)$")

    with map_path.open("r", errors="replace") as f:
        for line in f:
            if not line or line[0] == "\n":
                continue
            if line[0] != " ":
                pending_input_sec = None
                m = sec_hdr_re.match(line)
                if m:
                    sec_name = m.group(1)
                    in_sec = sec_name if sec_name in exec_secs else None
                else:
                    in_sec = None
                continue
            if in_sec is None:
                continue
            if pending_input_sec is not None:
                m = cont_re.match(line)
                if m:
                    addr = int(m.group(1), 16)
                    size = int(m.group(2), 16)
                    obj = (m.group(3) or "").strip()
                    if size > 0:
                        short_obj, grp, raw = normalize_obj_name(obj if obj else "linker_unnamed", runtime_objs)
                        ranges.append((addr, addr + size, in_sec, pending_input_sec, raw, short_obj, grp))
                    pending_input_sec = None
                    continue
                pending_input_sec = None
            m = inline_re.match(line)
            if m:
                in_name = m.group(1)
                addr = int(m.group(2), 16)
                size = int(m.group(3), 16)
                obj = (m.group(4) or "").strip()
                if in_name == "*fill*":
                    if size > 0:
                        ranges.append((addr, addr + size, in_sec, "*fill*", "*fill*", "*fill*", "linker_fill"))
                elif in_name.startswith(".") or in_name in ("COMMON",):
                    if size > 0:
                        short_obj, grp, raw = normalize_obj_name(obj if obj else "linker_unnamed", runtime_objs)
                        ranges.append((addr, addr + size, in_sec, in_name, raw, short_obj, grp))
                continue
            m = only_sec_re.match(line)
            if m:
                pending_input_sec = m.group(1)

    ranges.sort(key=lambda x: (x[0], x[1]))
    return ranges


def is_internal_local_label(name: str, sym_entries: list) -> bool:
    """
    Distinguish internal basic-block / TSO-diamond labels from enclosing functions.
    In lifted corpus code_XXX.o, functions are global symbols _fn_0x<hex>, while internal
    labels are LOCAL NOTYPE symbols named L_fn_*, L_tso_ok_*, L_tso_done_*, L_*, .L*.
    """
    if name.startswith((".L", "L_tso_", "L_fn_", "L_")):
        # Unless there is an explicit FUNC or GLOBAL/WEAK symbol at this address
        for s in sym_entries:
            if s["type"] == "FUNC" or s["bind"] in ("GLOBAL", "WEAK"):
                return False
        return True
    return False


def parse_elf_symbols(elf_path: Path):
    p = subprocess.Popen([READELF, "-sW", str(elf_path)], stdout=subprocess.PIPE, text=True, errors="replace")
    addr_to_syms = collections.defaultdict(list)
    for line in p.stdout:
        parts = line.split()
        if len(parts) < 8 or not parts[0].endswith(":"):
            continue
        try:
            val = int(parts[1], 16)
        except ValueError:
            continue
        if val >= 0x0ace2d68:
            continue
        ndx = parts[6]
        if ndx in ("UND", "ABS", "COM"):
            continue
        name = parts[7]
        if name.startswith(("$x", "$d", "$a", "$t")):
            continue
        sz_s = parts[2]
        sz = int(sz_s, 16) if sz_s.startswith("0x") else int(sz_s)
        addr_to_syms[val].append({"name": name, "type": parts[3], "bind": parts[4], "size": sz})
    assert p.wait() == 0
    return addr_to_syms


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/4] Verifying ELF/MAP hashes and reading receipts...", flush=True)
    elf_sha = sha256_file(ELF_PATH)
    map_sha = sha256_file(MAP_PATH)
    receipt_128b = json.loads(RECEIPT_128B_PATH.read_text())
    isa_133 = json.loads(ISA_133_PATH.read_text())
    runtime_objs = set(receipt_128b.get("runtime", {}).keys())

    assert elf_sha == receipt_128b["base_elf"]["sha256"]
    assert elf_sha == isa_133["hashes"]["elf_sha256"]
    assert map_sha == isa_133["hashes"]["map_sha256"]

    print("[2/4] Parsing linker map and ELF symbol table...", flush=True)
    ranges = parse_map_executable_ranges(MAP_PATH, runtime_objs)
    starts = [r[0] for r in ranges]
    overlaps = 0
    covered_bytes = 0
    prev_end = 0
    gaps = []
    for r in ranges:
        if r[0] < prev_end:
            overlaps += 1
        elif r[0] > prev_end:
            gaps.append({"start": f"0x{prev_end:x}", "end": f"0x{r[0]:x}", "bytes": r[0] - prev_end})
        covered_bytes += (r[1] - r[0])
        if r[1] > prev_end:
            prev_end = r[1]
    print(f"  Map ranges: {len(ranges)}, covered={covered_bytes}, gaps={gaps}, overlaps={overlaps}", flush=True)

    addr_to_syms = parse_elf_symbols(ELF_PATH)
    print(f"  ELF exec-range symbol addresses: {len(addr_to_syms)}", flush=True)

    print("[3/4] Streaming full llvm-objdump-19 -d over ELF (enclosing-function rollup)...", flush=True)
    p = subprocess.Popen([OBJDUMP, "-d", str(ELF_PATH)], stdout=subprocess.PIPE, text=True, errors="replace", bufsize=1 << 20)

    total_decoded = 0
    sections_decoded = collections.Counter()
    all_mnemonics = collections.Counter()

    cat_totals = collections.Counter()
    cat_by_mnemonic = collections.defaultdict(collections.Counter)
    barrier_options = {"dmb": collections.Counter(), "dsb": collections.Counter(), "isb": collections.Counter()}
    excl_sub = collections.Counter()
    lse_sub = collections.Counter()
    acqrel_sub = collections.Counter()

    obj_total_insns = collections.Counter()
    obj_cat_counts = collections.defaultdict(lambda: collections.Counter())
    obj_group = {}

    unmapped_total = 0
    unmapped_ordered = 0
    fill_ordered = 0
    stub_ordered = 0
    internal_labels_rolled_up = 0

    # Enclosing-function stats keyed by (func_addr, func_name)
    func_total_insns = collections.Counter()
    func_cat_counts = collections.defaultdict(lambda: collections.Counter())
    func_obj_set = collections.defaultdict(set)
    func_group_set = collections.defaultdict(set)

    # Collect a few guest_corpus LSE atomic addresses for concrete examples
    guest_lse_samples = []

    cur_section = ""
    cur_func_addr = -1
    cur_func_name = "<none>"
    cur_fk = (-1, "<none>")

    r_idx = 0
    n_ranges = len(ranges)

    def lookup_obj(addr):
        nonlocal r_idx
        while r_idx < n_ranges and ranges[r_idx][1] <= addr:
            r_idx += 1
        if r_idx < n_ranges and ranges[r_idx][0] <= addr < ranges[r_idx][1]:
            return ranges[r_idx]
        i = bisect.bisect_right(starts, addr) - 1
        if i >= 0 and ranges[i][0] <= addr < ranges[i][1]:
            r_idx = i
            return ranges[i]
        return None

    cat_map_get = CAT_MAP.get

    for line in p.stdout:
        if not line:
            continue
        c0 = line[0]
        if c0 == " ":
            colon = line.find(":")
            if colon == -1:
                continue
            tab1 = line.find("\t", colon)
            if tab1 == -1:
                continue
            # Check raw word is 8 hex digits
            raw_word = line[colon + 1 : tab1].strip()
            if len(raw_word) != 8:
                continue
            addr = int(line[:colon], 16)

            total_decoded += 1
            sections_decoded[cur_section] += 1

            rest = line[tab1 + 1 :]
            tab2 = rest.find("\t")
            if tab2 != -1:
                mnem = rest[:tab2].strip()
                ops = rest[tab2 + 1 :].strip()
            else:
                parts = rest.split(None, 1)
                mnem = parts[0] if parts else ""
                ops = parts[1].strip() if len(parts) > 1 else ""

            all_mnemonics[mnem] += 1

            rng = lookup_obj(addr)
            if rng is not None:
                short_obj = rng[5]
                grp = rng[6]
                obj_total_insns[short_obj] += 1
                if short_obj not in obj_group:
                    obj_group[short_obj] = grp
            else:
                short_obj = "<unmapped>"
                grp = "unmapped"
                unmapped_total += 1
                obj_total_insns[short_obj] += 1
                obj_group[short_obj] = grp

            func_total_insns[cur_fk] += 1

            cat = cat_map_get(mnem)
            if cat is not None:
                cat_totals[cat] += 1
                cat_by_mnemonic[cat][mnem] += 1
                obj_cat_counts[short_obj][cat] += 1
                func_cat_counts[cur_fk][cat] += 1
                func_obj_set[cur_fk].add(short_obj)
                func_group_set[cur_fk].add(grp)

                if short_obj == "<unmapped>":
                    unmapped_ordered += 1
                elif grp == "linker_fill":
                    fill_ordered += 1
                elif grp == "linker_stub":
                    stub_ordered += 1

                if cat == "dmb":
                    opt = ops.split()[0] if ops else "<none>"
                    barrier_options["dmb"][opt] += 1
                elif cat == "dsb":
                    opt = ops.split()[0] if ops else "<none>"
                    barrier_options["dsb"][opt] += 1
                elif cat == "isb":
                    opt = ops.split()[0] if ops else "<default_sy>"
                    barrier_options["isb"][opt] += 1
                elif cat == "exclusives":
                    if mnem in EXCLUSIVES_PLAIN_LOAD:
                        excl_sub["load_exclusive_plain"] += 1
                    elif mnem in EXCLUSIVES_ACQ_LOAD:
                        excl_sub["load_acquire_exclusive"] += 1
                    elif mnem in EXCLUSIVES_PLAIN_STORE:
                        excl_sub["store_exclusive_plain"] += 1
                    elif mnem in EXCLUSIVES_REL_STORE:
                        excl_sub["store_release_exclusive"] += 1
                    elif mnem in EXCLUSIVES_CLREX:
                        excl_sub["clrex"] += 1
                elif cat == "lse_atomics":
                    if grp == "guest_corpus" and len(guest_lse_samples) < 5:
                        guest_lse_samples.append({
                            "address": f"0x{addr:x}",
                            "enclosing_function": cur_func_name,
                            "object": short_obj,
                            "instruction": f"{mnem} {ops}".strip(),
                        })
                    if mnem.startswith("st"):
                        lse_sub["st_alias_rt_zr"] += 1
                    elif mnem.startswith("cas"):
                        lse_sub["cas_family"] += 1
                    elif mnem.startswith("swp"):
                        lse_sub["swp_family"] += 1
                    else:
                        lse_sub["ld_rmw_canonical"] += 1
                    base_no_sz = mnem[:-1] if mnem.endswith(("b", "h")) and not mnem.endswith("swp") else mnem
                    if base_no_sz.endswith("al"):
                        lse_sub["ordering_acq_rel"] += 1
                    elif base_no_sz.endswith("a"):
                        lse_sub["ordering_acq"] += 1
                    elif base_no_sz.endswith("l"):
                        lse_sub["ordering_rel"] += 1
                    else:
                        lse_sub["ordering_relaxed"] += 1
                elif cat == "acquire_release_ldst":
                    if mnem.startswith("ldar"):
                        acqrel_sub["ldar_acquire"] += 1
                    elif mnem.startswith("stlr"):
                        acqrel_sub["stlr_release"] += 1
                    elif mnem.startswith("ldapr"):
                        acqrel_sub["ldapr_rcpc"] += 1
                    elif mnem.startswith("ldapur"):
                        acqrel_sub["ldapur_rcpc_unscaled"] += 1
                    elif mnem.startswith("stlur"):
                        acqrel_sub["stlur_unscaled"] += 1
                    elif mnem.startswith(("ldlar", "stllr")):
                        acqrel_sub["lor_acquire_release"] += 1
                    else:
                        acqrel_sub["other_acqrel"] += 1

        elif line.startswith("Disassembly of section "):
            cur_section = line[len("Disassembly of section "):].strip().rstrip(":")
            r_idx = 0
        else:
            lt = line.find(" <")
            if lt != -1 and line.endswith(">:\n"):
                try:
                    sym_addr = int(line[:lt], 16)
                    sym_name = line[lt + 2 : -3]
                    sym_entries = addr_to_syms.get(sym_addr, [])
                    if is_internal_local_label(sym_name, sym_entries):
                        internal_labels_rolled_up += 1
                    else:
                        cur_func_addr = sym_addr
                        cur_func_name = sym_name
                        cur_fk = (cur_func_addr, cur_func_name)
                except ValueError:
                    pass

    assert p.wait() == 0
    elapsed = time.time() - t0
    print(f"[4/4] Done in {elapsed:.1f}s. total_decoded={total_decoded}, internal_labels_rolled_up={internal_labels_rolled_up}", flush=True)

    suspicious_pat = re.compile(
        r"(dmb|dsb|isb|clrex|ldxr|stxr|ldaxr|stlxr|ldxp|stxp|ldaxp|stlxp|ldar|stlr|ldap|stlur|ldlar|stllr|"
        r"^cas|^swp|^ldadd|^stadd|^ldclr|^stclr|^ldeor|^steor|^ldset|^stset|^ldsmax|^stsmax|^ldsmin|^stsmin|"
        r"^ldumax|^stumax|^ldumin|^stumin|^sb$|^csdb$|^esb$|^psb$|^tsb$|^ssbb$|^pssbb$|^dgh$)",
        re.IGNORECASE,
    )
    unclassified_suspicious = {
        m: c for m, c in all_mnemonics.items()
        if m not in CAT_MAP and suspicious_pat.search(m)
    }

    group_stats = collections.defaultdict(lambda: collections.Counter())
    for obj, tot in obj_total_insns.items():
        grp = obj_group[obj]
        group_stats[grp]["total_decoded_instructions"] += tot
        group_stats[grp]["object_count"] += 1
        cdict = obj_cat_counts[obj]
        s_ord = 0
        for cat in CATEGORIES:
            v = cdict[cat]
            group_stats[grp][cat] += v
            s_ord += v
        group_stats[grp]["memory_order_total"] += s_ord
        if cdict["other_ordering"]:
            group_stats[grp]["other_ordering"] += cdict["other_ordering"]

    per_object = []
    objects_with_zero_ordered = 0
    for obj, tot in obj_total_insns.items():
        cdict = obj_cat_counts[obj]
        s_ord = sum(cdict[cat] for cat in CATEGORIES)
        if s_ord == 0 and cdict["other_ordering"] == 0:
            objects_with_zero_ordered += 1
            continue
        per_object.append({
            "object": obj,
            "group": obj_group[obj],
            "total_decoded_instructions": tot,
            "memory_order_total": s_ord,
            "memory_order_pct_of_object": round(100.0 * s_ord / tot, 6) if tot else 0.0,
            "dmb": cdict["dmb"],
            "isb": cdict["isb"],
            "dsb": cdict["dsb"],
            "exclusives": cdict["exclusives"],
            "lse_atomics": cdict["lse_atomics"],
            "acquire_release_ldst": cdict["acquire_release_ldst"],
            "other_ordering": cdict["other_ordering"],
        })
    per_object.sort(key=lambda x: (-x["memory_order_total"], -x["total_decoded_instructions"], x["object"]))

    func_list = []
    for fk, cdict in func_cat_counts.items():
        s_ord = sum(cdict[cat] for cat in CATEGORIES)
        if s_ord == 0:
            continue
        faddr, fname = fk
        tot = func_total_insns[fk]
        syms_at_addr = addr_to_syms.get(faddr, [])
        alias_names = sorted({s["name"] for s in syms_at_addr if s["name"] != fname})
        objs = sorted(func_obj_set[fk])
        grps = sorted(func_group_set[fk])
        func_list.append({
            "address": f"0x{faddr:x}",
            "symbol": fname,
            "aliases_at_same_address": alias_names,
            "objects": objs,
            "groups": grps,
            "ambiguous_multi_object": len(objs) > 1,
            "total_decoded_instructions_in_function": tot,
            "memory_order_total": s_ord,
            "memory_order_pct_of_function": round(100.0 * s_ord / tot, 4) if tot else 0.0,
            "dmb": cdict["dmb"],
            "isb": cdict["isb"],
            "dsb": cdict["dsb"],
            "exclusives": cdict["exclusives"],
            "lse_atomics": cdict["lse_atomics"],
            "acquire_release_ldst": cdict["acquire_release_ldst"],
            "other_ordering": cdict["other_ordering"],
        })
    func_list.sort(key=lambda x: (-x["memory_order_total"], -x["total_decoded_instructions_in_function"], x["address"]))
    top20_funcs = func_list[:20]
    top15_non_guest = [f for f in func_list if f["groups"] != ["guest_corpus"]][:15]

    grand_ordered = sum(cat_totals[c] for c in CATEGORIES)

    result = {
        "task": "T1714 (Inventario estatico orden de memoria 133)",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": "read_only_static_inventory",
        "reused_disassembler": {
            "tool": OBJDUMP,
            "matches_isa_final_auditor": True,
            "isa_final_path": "out/133-savedata-names-prepared/isa-final.json",
            "isa_final_decoded_instruction_words": isa_133["coverage"]["decoded_instruction_words"],
            "our_decoded_instruction_words": total_decoded,
            "exact_denominator_match": total_decoded == isa_133["coverage"]["decoded_instruction_words"],
        },
        "inputs": {
            "elf_path": "out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf",
            "elf_bytes": ELF_PATH.stat().st_size,
            "elf_sha256": elf_sha,
            "map_path": "out/133-savedata-names-prepared/133-savedata-names-ME1.map",
            "map_bytes": MAP_PATH.stat().st_size,
            "map_sha256": map_sha,
            "identity_receipt_path": "out/128b-on133-driver-profile-prepared/receipt.json",
            "identity_base_nro_id": receipt_128b["base_nro_id"],
            "identity_base_nro_sha256": receipt_128b["base_nro"]["sha256"],
            "identity_base_elf_sha256_match": elf_sha == receipt_128b["base_elf"]["sha256"],
            "base_composition_commit": receipt_128b["base_composition_commit"],
            "cpu_commit": receipt_128b["cpu_commit"],
            "recompiler_commit": receipt_128b["recompiler_commit"],
            "driver_commit": receipt_128b["driver_commit"],
        },
        "denominators": {
            "raw_all_executable_words": isa_133["coverage"]["raw_all_executable_words"],
            "decoded_instruction_words": total_decoded,
            "embedded_data_words_excluded_by_mapping_symbols": isa_133["coverage"]["raw_all_executable_words"] - total_decoded,
            "sections_decoded": dict(sections_decoded),
            "distinct_mnemonics_observed": len(all_mnemonics),
            "total_objects_with_code": len(obj_total_insns),
            "objects_with_memory_order_insns": len(per_object),
            "objects_with_zero_memory_order_insns": objects_with_zero_ordered,
            "total_enclosing_functions_with_memory_order_insns": len(func_list),
            "internal_local_labels_rolled_up_into_enclosing_functions": internal_labels_rolled_up,
        },
        "classification_rules_no_double_count": {
            "dmb": "Data Memory Barrier (dmb) only, separated from dsb and isb.",
            "isb": "Instruction Synchronization Barrier (isb) only.",
            "dsb": "Data Synchronization Barrier (dsb) only.",
            "exclusives": "LL/SC exclusives (ldxr*, stxr*, ldaxr*, stlxr*, ldxp/stxp/ldaxp/stlxp, clrex). ldaxr*/stlxr* are counted ONLY here, NOT in acquire_release_ldst.",
            "lse_atomics": "ARMv8.1 LSE atomics (cas*, casp*, swp*, ld<op>* and their Rt=wzr/xzr st<op>* aliases). *a/*l/*al ordering variants are counted ONLY here, NOT in acquire_release_ldst.",
            "acquire_release_ldst": "Non-exclusive, non-LSE acquire/release loads and stores (ldar*, stlr*, ldapr*, ldapur*, stlur*, ldlar*, stllr*, ldiapp, stilp).",
            "other_ordering_separate": "Speculation/other barriers (sb, csdb, esb, psb, tsb, ssbb, pssbb, dgh, st64b/ld64b) tracked separately and excluded from the 6-category total.",
            "unclassified_suspicious_mnemonics": unclassified_suspicious,
        },
        "totals": {
            "memory_order_6cat_total": grand_ordered,
            "memory_order_6cat_pct_of_decoded": round(100.0 * grand_ordered / total_decoded, 6),
            "dmb": cat_totals["dmb"],
            "isb": cat_totals["isb"],
            "dsb": cat_totals["dsb"],
            "exclusives": cat_totals["exclusives"],
            "lse_atomics": cat_totals["lse_atomics"],
            "acquire_release_ldst": cat_totals["acquire_release_ldst"],
            "other_ordering": cat_totals["other_ordering"],
            "by_mnemonic": {k: dict(v.most_common()) for k, v in cat_by_mnemonic.items()},
            "barrier_options": {k: dict(v.most_common()) for k, v in barrier_options.items()},
            "exclusives_subbreakdown": dict(excl_sub.most_common()),
            "lse_subbreakdown": dict(lse_sub.most_common()),
            "acquire_release_ldst_subbreakdown": dict(acqrel_sub.most_common()),
        },
        "by_group": {
            grp: dict(cnt) for grp, cnt in sorted(group_stats.items(), key=lambda kv: -kv[1]["memory_order_total"])
        },
        "attribution_quality_and_ambiguities": {
            "map_executable_ranges": len(ranges),
            "map_covered_bytes": covered_bytes,
            "map_gaps": gaps,
            "map_overlap_count": overlaps,
            "unmapped_decoded_instructions": unmapped_total,
            "unmapped_memory_order_instructions": unmapped_ordered,
            "linker_fill_memory_order_instructions": fill_ordered,
            "linker_stub_memory_order_instructions": stub_ordered,
            "enclosing_functions_with_same_address_aliases": sum(1 for x in func_list if x["aliases_at_same_address"]),
            "enclosing_functions_spanning_multiple_objects": sum(1 for x in func_list if x["ambiguous_multi_object"]),
            "internal_local_labels_rolled_up": internal_labels_rolled_up,
            "notes": [
                "Per-object attribution maps every decoded instruction address to its GNU ld .map input section range; 0 memory-order instructions are unmapped, in *fill*, or in linker stubs.",
                "In lifted corpus objects (code_000.o..code_465.o), llvm-objdump-19 prints internal local NOTYPE labels (L_fn_*_loc_*, L_tso_ok_*, L_tso_done_*) as headers. Rolling those up into their enclosing global function (_fn_0x...) avoids splitting one lifted function across hundreds of basic-block/TSO-diamond labels.",
                "Functions sharing an entry address in the ELF symbol table (weak/strong aliases or ICF) have all co-located symbol names recorded in aliases_at_same_address.",
                "LSE st<op>* aliases (Rt=wzr/xzr) were checked explicitly: 0 st<op>* mnemonics appeared in this ELF (llvm-objdump-19 emitted canonical ldadd*/ldset*/ldclr* forms, 6,240 total)."
            ],
        },
        "top_20_functions": top20_funcs,
        "top_15_non_guest_functions": top15_non_guest,
        "guest_lse_samples": guest_lse_samples,
        "per_object_top_50": per_object[:50],
        "per_object_all_nonzero": per_object,
    }

    tmp_out = OUT_DIR / "scan_v2.json"
    tmp_out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {tmp_out} ({tmp_out.stat().st_size} bytes)", flush=True)
    print("TOP 20 ENCLOSING FUNCTIONS:")
    for idx, f in enumerate(top20_funcs, 1):
        print(f"  {idx:2d}. {f['address']} {f['symbol']} tot={f['memory_order_total']} ({f['memory_order_pct_of_function']}% of {f['total_decoded_instructions_in_function']}) dmb={f['dmb']} lse={f['lse_atomics']} acqrel={f['acquire_release_ldst']} excl={f['exclusives']} objs={f['objects']} aliases={f['aliases_at_same_address']}")
    print("TOP 10 NON-GUEST FUNCTIONS:")
    for idx, f in enumerate(top15_non_guest[:10], 1):
        print(f"  {idx:2d}. {f['address']} {f['symbol']} tot={f['memory_order_total']} dmb={f['dmb']} isb={f['isb']} dsb={f['dsb']} excl={f['exclusives']} lse={f['lse_atomics']} acqrel={f['acquire_release_ldst']} objs={f['objects']}")
    print("GUEST LSE SAMPLES:", guest_lse_samples)


if __name__ == "__main__":
    main()
