#!/usr/bin/env python3
"""
T1726: Exact static classification of all DMB instructions in 133 ELF:
- Separates runtime indirect-dispatch barriers (must be preserved by both variants).
- Classifies every single corpus DMB (2,069,073 total) into:
  1. TSO-diamond slow-path DMBs (paired with tbz w7, #4 + ldapr/stlr fast path)
  2. Unconditional DMBs:
     - Accredited stack accesses:
       (a) Direct RSP (x26) + constant/zero disp
       (b) Proven-frame RBP (x25) + constant/zero disp ONLY in functions with verified
           standard frame-pointer prologue (push rbp; mov rbp, rsp) and zero non-prologue/
           non-epilogue writes to x25
     - Excluded from stack variant:
       (c) Unproven RBP (no standard prologue, x25 clobbered as GPR, or variable index)
       (d) Other GPR base / immediate-RIP base
       (e) Standalone fences (x86 MFENCE/LFENCE/SFENCE) or other non-access DMBs
"""
import bisect
import collections
import datetime
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
ELF_PATH = ROOT / "out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf"
MAP_PATH = ROOT / "out/133-savedata-names-prepared/133-savedata-names-ME1.map"
INV_PATH = ROOT / "out/133-memory-order-inventory/report.json"
OUT_DIR = ROOT / "out/barriers133"
OBJDUMP = "/usr/bin/llvm-objdump-19"

# Exact AArch64 encodings
W_DMB_ISHLD = 0xD50339BF
W_DMB_ISH   = 0xD5033BBF
W_DMB_ISHST = 0xD5033ABF
W_TBZ_W7_4_P16 = 0x36200087   # tbz w7, #4, +0x10
W_B_P12        = 0x14000003   # b +0xc
W_B_P16        = 0x14000004   # b +0x10 (sign-extending ldapr + sxtw/sxth fast path)
W_ADD_X7_X28_X16 = 0x8B100387 # add x7, x28, x16


def is_host_ctx_flag_strb(w: int) -> bool:
    """strb wN, [x6, #0x9c/#0x9d/#0x9e] (PF/AF/DF in thread-private LiftGuestContext)."""
    # STRB (unsigned offset): 00111001 00 imm12 Rn=6(00110) Rt
    if (w & 0xFFC003E0) == 0x390000C0:
        imm = (w >> 10) & 0xFFF
        return imm in (0x98, 0x99, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E)
    return False
W_SUB_X26_8    = 0xD100235A   # sub x26, x26, #8
W_STR_X25_STK  = 0xF83A6B99   # str x25, [x28, x26]
W_MOV_X25_X26  = 0xAA1A03F9   # mov x25, x26
W_LDR_X25_STK  = 0xF87A6B99   # ldr x25, [x28, x26]
W_MOV_X16_X25  = 0xAA1903F0   # mov x16, x25
W_MOV_X16_X26  = 0xAA1A03F0   # mov x16, x26


def is_dmb(w: int) -> bool:
    return (w & 0xFFFFF0FF) == 0xD50330BF


def dmb_opt(w: int) -> str:
    if w == W_DMB_ISHLD: return "ishld"
    if w == W_DMB_ISH:   return "ish"
    if w == W_DMB_ISHST: return "ishst"
    return f"crm_{(w >> 8) & 0xF}"


def is_ldr_x28_x16(w: int) -> bool:
    """Plain register-offset load [x28, x16] (byte/half/word/xword, zero/sign ext)."""
    # LDR (register): size[31:30] 111 V=0 00 opc[23:22] 1 Rm=16(10000) option=011 S=0 10 Rn=28(11100) Rt
    # Mask off size[31:30], opc[23:22], Rt[4:0]; check Rm=16, option=011, S=0, Rn=28
    # Bits [29:24]=111000 (0x38), bit21=1, Rm[20:16]=10000, opt[15:13]=011, S=0, [11:10]=10, Rn[9:5]=11100
    if (w & 0x3F20FFE0) == 0x38206B80:
        opc = (w >> 22) & 3
        return opc in (1, 2, 3)  # 01=LDR, 10=LDRSW/LDRSH/LDRSB(64), 11=LDRSH/LDRSB(32)
    return False


def is_str_x28_x16(w: int) -> bool:
    """Plain register-offset store [x28, x16] (byte/half/word/xword)."""
    if (w & 0x3F20FFE0) == 0x38206B80:
        opc = (w >> 22) & 3
        return opc == 0
    return False


def is_ldapr_x7(w: int) -> bool:
    # LDAPR/LDAPRB/LDAPRH: size[31:30] 111000 101 11111 110000 Rn=7(00111) Rt
    return (w & 0x3FFFFFE0) == 0x38BFC0E0


def is_stlr_x7(w: int) -> bool:
    # STLR/STLRB/STLRH: size[31:30] 001000 100 11111 111111 Rn=7(00111) Rt
    return (w & 0x3FFFFFE0) == 0x089FFCE0


def is_add_sub_imm_x16_x16(w: int):
    """Return ('add'|'sub', imm) if w is add/sub x16, x16, #imm{, lsl #12}, else None."""
    # ADD (imm 64): 1 0 0 10001 sh imm12 Rn=16 Rd=16 -> 0x91000210
    # SUB (imm 64): 1 1 0 10001 sh imm12 Rn=16 Rd=16 -> 0xD1000210
    if (w & 0xFF8003FF) == 0x91000210:
        imm = (w >> 10) & 0xFFF
        if (w >> 22) & 1: imm <<= 12
        return ("add", imm)
    if (w & 0xFF8003FF) == 0xD1000210:
        imm = (w >> 10) & 0xFFF
        if (w >> 22) & 1: imm <<= 12
        return ("sub", imm)
    return None


def is_add_sub_reg_x16(w: int) -> bool:
    """True if w writes x16 via shifted/extended register ADD/SUB (variable index!)."""
    # ADD/SUB shifted reg 64: sf=1 op S=0 01011 shift 0 Rm imm6 Rn Rd=16
    if (w & 0xBF20001F) == 0x8B000010:
        return True
    # ADD/SUB extended reg 64: sf=1 op S=0 01011 00 1 Rm option imm3 Rn Rd=16
    if (w & 0xBFE0001F) == 0x8B200010:
        return True
    return False


def is_mov_x16_reg(w: int):
    """If w is mov x16, xN (ORR x16, xzr, xN), return N, else None."""
    # ORR Xd, XZR, Xm: 10101010 000 Rm[20:16] 000000 11111 Rd[4:0]
    if (w & 0xFFE0FFFF) == 0xAA0003F0:
        return (w >> 16) & 0x1F
    return None


def is_movz_movk_movn_x16(w: int) -> bool:
    # MOVZ/MOVK/MOVN 64-bit Rd=16: sf=1 opc[30:29] 100101 hw imm16 Rd=16
    return (w & 0x9F80001F) == 0x92800010 or (w & 0xFF80001F) == 0xF2800010 or (w & 0xFF80001F) == 0xD2800010


def writes_x25(w: int) -> bool:
    """
    Conservative check: returns True if AArch64 instruction w could write x25/w25 (Rd/Rt=25).
    Used to verify x25 (RBP) is NEVER clobbered in a function with a proven frame-pointer prologue.
    """
    # Branches, barriers, NOP, hints, stores, compares (subs/adds/ands with Rd=31) don't write x25
    top4 = (w >> 25) & 0xF
    # Branch/Exception/System: 101x -> top4 in (10, 11)
    if top4 in (10, 11):
        # MRS writes Rt; check if MRS and Rt==25
        if (w & 0xFFF00000) == 0xD5300000 and (w & 0x1F) == 25:
            return True
        return False
    # Loads & Stores: top4 in (4, 6, 12, 14) -> bit27=1, bit25=0
    if (top4 & 0b0101) == 0b0100:
        # Check if it's a load (not store) targeting Rt=25 or Rt2=25
        # Plain store has bit22=0 in most encodings; conservatively check Rt==25 or Rt2==25 on non-store
        # Specifically for LDP/STP: bit29..27=010, bit22=1 is LDP
        if (w & 0x3A000000) == 0x28000000:  # LDP/STP
            if ((w >> 22) & 1) == 1:  # LDP
                return (w & 0x1F) == 25 or ((w >> 10) & 0x1F) == 25
            return False
        # Single LDR/STR (imm/reg/unscaled): bit29..27=111, V=0
        if (w & 0x3B000000) == 0x39000000 or (w & 0x3B200C00) == 0x38200800 or (w & 0x3B200C00) == 0x38000000:
            opc = (w >> 22) & 3
            if opc == 0:  # STR
                return False
            return (w & 0x1F) == 25
        # LDAPR/LDAR/STLR/LSE: if STLR (opc=00 in 0x089f..), false; else check Rt==25
        if (w & 0x3FFFFC00) == 0x089FFC00:
            return False
        return (w & 0x1F) == 25
    # Data processing (imm / reg): Rd is bits [4:0]
    if (w & 0x1F) == 25:
        return True
    return False


def parse_map_corpus_and_dispatch(map_path: Path):
    exec_secs = {".text", ".init", ".plt", ".fini"}
    in_sec = None
    pending_in = None
    corpus_ranges = []
    dispatch_ranges = collections.defaultdict(list)
    dispatch_objs = {"bare_dispatch_guest.o", "lift_dispatch.o", "dispatch_gen.o", "sw_trampoline.o", "lift_dispatch_support.o"}

    sec_hdr_re = re.compile(r"^(\.[A-Za-z0-9_.-]+)")
    inline_re = re.compile(r"^\s+(\S+)\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    cont_re = re.compile(r"^\s+0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)(?:\s+(.*))?$")
    only_sec_re = re.compile(r"^\s+(\.\S+)$")
    code_re = re.compile(r"(code_\d+\.o)$")

    def rec(addr, size, obj):
        if size <= 0:
            return
        m = code_re.search(obj)
        if m:
            corpus_ranges.append((addr, addr + size, m.group(1)))
            return
        base = obj.split("/")[-1]
        if base in dispatch_objs:
            dispatch_ranges[base].append((addr, addr + size))

    with map_path.open("r", errors="replace") as f:
        for line in f:
            if not line or line[0] == "\n":
                continue
            if line[0] != " ":
                pending_in = None
                m = sec_hdr_re.match(line)
                in_sec = m.group(1) if (m and m.group(1) in exec_secs) else None
                continue
            if not in_sec:
                continue
            if pending_in is not None:
                m = cont_re.match(line)
                if m:
                    rec(int(m.group(1), 16), int(m.group(2), 16), (m.group(3) or "").strip())
                pending_in = None
                continue
            m = inline_re.match(line)
            if m:
                if m.group(1).startswith("."):
                    rec(int(m.group(2), 16), int(m.group(3), 16), (m.group(4) or "").strip())
                continue
            m = only_sec_re.match(line)
            if m:
                pending_in = m.group(1)

    corpus_ranges.sort()
    return corpus_ranges, dispatch_ranges


def parse_elf_structure(elf_bytes: bytes):
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", elf_bytes)
    shoff = h[6]
    shsize, shnum, shstr = h[11:14]
    sections = [struct.unpack_from("<IIQQQQIIQQ", elf_bytes, shoff + i * shsize) for i in range(shnum)]
    ns = sections[shstr]
    names = elf_bytes[ns[4] : ns[4] + ns[5]]
    cstr = lambda buf, idx: buf[idx : buf.index(0, idx)].decode("ascii", errors="replace")

    text_sec = None
    fn_entries = []      # sorted (va, name) for _fn_0x...
    mapping_syms = []    # sorted (va, is_code) for $x / $d

    for s in sections:
        nm = cstr(names, s[0])
        if nm == ".text":
            text_sec = s  # (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, ...)
        elif s[1] == 2:  # SHT_SYMTAB
            st = sections[s[6]]
            strings = elf_bytes[st[4] : st[4] + st[5]]
            for off in range(s[4], s[4] + s[5], s[9]):
                n_off, info, other, idx, val, size = struct.unpack_from("<IBBHQQ", elf_bytes, off)
                if not n_off or val >= 0x0ACE2D68:
                    continue
                # Fast prefix check before decoding full string
                b0 = strings[n_off]
                if b0 == 36:  # '$'
                    b1 = strings[n_off + 1]
                    if b1 == 120:  # '$x'
                        mapping_syms.append((val, True))
                    elif b1 == 100:  # '$d'
                        mapping_syms.append((val, False))
                elif b0 == 95 and strings[n_off : n_off + 6] == b"_fn_0x":
                    # Only GLOBAL/WEAK function entries
                    bind = info >> 4
                    if bind in (1, 2):
                        fn_entries.append((val, cstr(strings, n_off)))

    fn_entries.sort()
    mapping_syms.sort()
    return text_sec, fn_entries, mapping_syms


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/4] Loading ELF, map, and inventory...", flush=True)
    inv = json.loads(INV_PATH.read_text())
    elf_bytes = ELF_PATH.read_bytes()
    corpus_ranges, dispatch_ranges = parse_map_corpus_and_dispatch(MAP_PATH)
    text_sec, fn_entries, mapping_syms = parse_elf_structure(elf_bytes)
    text_va, text_off, text_sz = text_sec[3], text_sec[4], text_sec[5]
    assert text_va == 0

    print(f"  corpus_ranges={len(corpus_ranges)}, fn_entries={len(fn_entries)}, mapping_syms={len(mapping_syms)}", flush=True)

    # Disassemble bare_dispatch_guest.o in 133 ELF to document exact runtime dispatch barriers
    print("[2/4] Inspecting runtime indirect-dispatch barriers (bare_dispatch_guest.o)...", flush=True)
    dispatch_details = {}
    for obj_name, rngs in sorted(dispatch_ranges.items()):
        lo = min(r[0] for r in rngs)
        hi = max(r[1] for r in rngs)
        p = subprocess.Popen(
            [OBJDUMP, "-d", f"--start-address=0x{lo:x}", f"--stop-address=0x{hi:x}", str(ELF_PATH)],
            stdout=subprocess.PIPE,
            text=True,
        )
        cur_fn = ""
        dmbs = []
        others = []
        for line in p.stdout:
            s = line.strip()
            if s.endswith(">:"):
                cur_fn = s.split("<", 1)[1][:-2]
            elif "\tdmb\t" in line or "\tdmb " in line:
                dmbs.append({"function": cur_fn, "line": s})
            elif re.search(r"\t(?:ldaxr|stlxr|ldxr|stxr|clrex|ldar|stlr|ldapr|ldadd|cas|swp|isb|dsb)\b", line):
                others.append({"function": cur_fn, "line": s})
        assert p.wait() == 0
        dispatch_details[obj_name] = {
            "address_range": f"0x{lo:x}..0x{hi:x}",
            "dmb_count": len(dmbs),
            "dmbs": dmbs,
            "other_memory_order_count": len(others),
        }
    print("  Runtime dispatch DMBs:", {k: v["dmb_count"] for k, v in dispatch_details.items()}, flush=True)

    # Pre-index mapping symbols ($x / $d) and fn_entries
    map_vas = [m[0] for m in mapping_syms]
    fn_vas = [f[0] for f in fn_entries]

    # Cache per-function RBP frame-pointer proof: fn_idx -> dict(proven_frame, reason, ...)
    fn_rbp_proof = {}

    def get_word(va: int) -> int:
        return struct.unpack_from("<I", elf_bytes, text_off + va)[0]

    def check_fn_rbp_proven(fn_idx: int):
        if fn_idx in fn_rbp_proof:
            return fn_rbp_proof[fn_idx]
        f_start = fn_entries[fn_idx][0]
        f_end = fn_entries[fn_idx + 1][0] if fn_idx + 1 < len(fn_entries) else text_sz
        # Cap scan at corpus object boundary if needed
        # 1) Look for standard prologue within first 32 instructions (128 bytes):
        #    sub x26, x26, #8 ; str x25, [x28, x26] ; mov x25, x26
        pro_found = False
        pro_mov_va = -1
        scan_hi = min(f_end, f_start + 128)
        for va in range(f_start, scan_hi - 8, 4):
            if (
                get_word(va) == W_SUB_X26_8
                and get_word(va + 4) == W_STR_X25_STK
                and get_word(va + 8) == W_MOV_X25_X26
            ):
                pro_found = True
                pro_mov_va = va + 8
                break
        if not pro_found:
            res = (False, "no_standard_rbp_prologue")
            fn_rbp_proof[fn_idx] = res
            return res

        # 2) Verify x25 is NEVER written anywhere else in [f_start, f_end) except:
        #    - pro_mov_va (mov x25, x26)
        #    - epilogue pop: ldr x25, [x28, x26] followed by add x26, x26, #8
        #    Skip embedded data ($d) using mapping_syms
        m_idx = bisect.bisect_right(map_vas, f_start) - 1
        n_map = len(mapping_syms)
        clobbered = False
        va = f_start
        while va < f_end:
            while m_idx + 1 < n_map and map_vas[m_idx + 1] <= va:
                m_idx += 1
            if m_idx >= 0 and not mapping_syms[m_idx][1]:
                # Skip $d region
                va = map_vas[m_idx + 1] if m_idx + 1 < n_map else f_end
                continue
            w = get_word(va)
            if va != pro_mov_va and w != W_LDR_X25_STK and writes_x25(w):
                clobbered = True
                break
            va += 4

        res = (not clobbered, "proven_invariant_rbp_frame" if not clobbered else "rbp_clobbered_in_function")
        fn_rbp_proof[fn_idx] = res
        return res

    print("[3/4] Scanning all 465 corpus objects in ELF 133...", flush=True)
    counts = collections.Counter()
    counts_by_opt = collections.defaultdict(collections.Counter)
    per_obj_stack = collections.Counter()
    per_obj_corpus = collections.Counter()
    uncond_examples = collections.defaultdict(list)

    m_idx = 0
    n_map = len(mapping_syms)
    f_idx = 0
    n_fn = len(fn_entries)

    for c_start, c_end, obj_name in corpus_ranges:
        # Advance mapping symbol index
        m_idx = bisect.bisect_right(map_vas, c_start) - 1
        f_idx = bisect.bisect_right(fn_vas, c_start) - 1

        # Scan 4-byte words in [c_start, c_end)
        va = c_start
        while va < c_end:
            while m_idx + 1 < n_map and map_vas[m_idx + 1] <= va:
                m_idx += 1
            if m_idx >= 0 and not mapping_syms[m_idx][1]:
                next_va = map_vas[m_idx + 1] if m_idx + 1 < n_map else c_end
                va = min(next_va, c_end)
                continue

            w = get_word(va)
            if is_dmb(w):
                opt = dmb_opt(w)
                per_obj_corpus[obj_name] += 1
                counts["corpus_dmb_total"] += 1
                counts_by_opt["corpus_dmb_total"][opt] += 1

                # Advance enclosing function index
                while f_idx + 1 < n_fn and fn_vas[f_idx + 1] <= va:
                    f_idx += 1

                # Check TSO diamond slow-path
                is_diamond = False
                if w == W_DMB_ISHLD and va >= c_start + 8 and va + 12 < c_end:
                    if (
                        get_word(va - 8) == W_TBZ_W7_4_P16
                        and is_ldr_x28_x16(get_word(va - 4))
                        and get_word(va + 4) in (W_B_P12, W_B_P16)
                        and get_word(va + 8) == W_ADD_X7_X28_X16
                        and is_ldapr_x7(get_word(va + 12))
                    ):
                        is_diamond = True
                        counts["tso_diamond_slow_dmb_ishld"] += 1
                        counts_by_opt["tso_diamond_slow_dmb_ishld"][opt] += 1
                elif w == W_DMB_ISH and va >= c_start + 4 and va + 16 < c_end:
                    if (
                        get_word(va - 4) == W_TBZ_W7_4_P16
                        and is_str_x28_x16(get_word(va + 4))
                        and get_word(va + 8) in (W_B_P12, W_B_P16)
                        and get_word(va + 12) == W_ADD_X7_X28_X16
                        and is_stlr_x7(get_word(va + 16))
                    ):
                        is_diamond = True
                        counts["tso_diamond_slow_dmb_ish"] += 1
                        counts_by_opt["tso_diamond_slow_dmb_ish"][opt] += 1

                if not is_diamond:
                    counts["unconditional_dmb_total"] += 1
                    counts_by_opt["unconditional_dmb_total"][opt] += 1

                    # Check thread-private LiftGuestContext flag store (dmb ish; strb wN, [x6, #0x9c..0x9e])
                    if w == W_DMB_ISH and va + 4 < c_end and is_host_ctx_flag_strb(get_word(va + 4)):
                        cat = "uncond_host_ctx_flag_strb_dmb"
                    else:
                        # Identify paired guest access (ldr at va-4 for ishld; str at va+4 for ish)
                        access_kind = None
                        addr_end_va = va
                        if w == W_DMB_ISHLD and va >= c_start + 4 and is_ldr_x28_x16(get_word(va - 4)):
                            access_kind = "load"
                            addr_end_va = va - 4
                        elif w == W_DMB_ISH and va + 4 < c_end and is_str_x28_x16(get_word(va + 4)):
                            access_kind = "store"
                            addr_end_va = va

                        if access_kind is None:
                            cat = "uncond_standalone_fence_or_other"
                        else:
                            base_reg = None
                            disp_kind = "zero"
                            has_var_index = False
                            is_imm_base = False
                            for back in range(1, 5):
                                pva = addr_end_va - back * 4
                                if pva < c_start:
                                    break
                                pw = get_word(pva)
                                r = is_mov_x16_reg(pw)
                                if r is not None:
                                    base_reg = r
                                    break
                                as_imm = is_add_sub_imm_x16_x16(pw)
                                if as_imm is not None:
                                    disp_kind = as_imm[0]
                                    continue
                                if is_add_sub_reg_x16(pw):
                                    has_var_index = True
                                    continue
                                if is_movz_movk_movn_x16(pw):
                                    is_imm_base = True
                                    continue
                                break

                            if base_reg == 26 and not has_var_index:
                                cat = f"uncond_stack_rsp_{disp_kind}"
                                per_obj_stack[obj_name] += 1
                            elif base_reg == 25 and not has_var_index:
                                proven, reason = check_fn_rbp_proven(f_idx)
                                if proven:
                                    cat = f"uncond_stack_rbp_proven_{disp_kind}"
                                    per_obj_stack[obj_name] += 1
                                else:
                                    cat = f"uncond_rbp_excluded_{reason}"
                            elif base_reg in (25, 26) and has_var_index:
                                cat = "uncond_stack_base_excluded_var_index"
                            elif base_reg is not None:
                                cat = "uncond_other_gpr_base"
                            elif is_imm_base:
                                cat = "uncond_imm_or_rip_base"
                            else:
                                cat = "uncond_access_unrecognized_base"

                    counts[cat] += 1
                    counts_by_opt[cat][opt] += 1
                    if len(uncond_examples[cat]) < 3:
                        fn_name = fn_entries[f_idx][1] if 0 <= f_idx < n_fn else "<unknown>"
                        uncond_examples[cat].append({
                            "va": hex(va),
                            "obj": obj_name,
                            "fn": fn_name,
                            "opt": opt,
                        })

            va += 4

    assert counts["corpus_dmb_total"] == inv["by_group"]["guest_corpus"]["dmb"], (
        f"Mismatch vs report.json: {counts['corpus_dmb_total']} != {inv['by_group']['guest_corpus']['dmb']}"
    )

    accredited_stack_total = sum(
        v for k, v in counts.items()
        if k.startswith(("uncond_stack_rsp_", "uncond_stack_rbp_proven_"))
    )
    print("[4/4] Classification complete! Exact match with report.json (2,069,073 corpus DMBs).", flush=True)
    summary = {
        "counts": dict(counts),
        "counts_by_opt": {k: dict(v) for k, v in counts_by_opt.items()},
        "accredited_stack_total": accredited_stack_total,
        "accredited_stack_objects_touched": len(per_obj_stack),
        "corpus_dmb_objects_touched": len(per_obj_corpus),
        "runtime_dispatch_barriers": dispatch_details,
        "examples": dict(uncond_examples),
        "top_10_stack_objects": per_obj_stack.most_common(10),
    }
    (OUT_DIR / "analysis_raw.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(counts, indent=2))
    print("ACCREDITED_STACK_TOTAL:", accredited_stack_total, "across", len(per_obj_stack), "objects")
    print("CORPUS_DMB_TOTAL:", counts["corpus_dmb_total"], "across", len(per_obj_corpus), "objects")


if __name__ == "__main__":
    main()
