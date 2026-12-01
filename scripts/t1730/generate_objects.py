#!/usr/bin/env python3
"""
T1730: Generate experimental DMB->NOP corpus objects for barriers133/stack and
barriers133/corpus directly from copies of the accredited 133 corpus .o files.
Preserves all ELF headers, symbols, relocations, sizes, and every byte outside
authorized DMB offsets. Emits verifiable BINARY_TRANSFORM receipts (NOT compile
receipts and NOT global provenance PASS).
"""
import bisect
import collections
import datetime
import gzip
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
CTRL = ROOT / "out/133-savedata-names-prepared"
CTRL_MAP = CTRL / "133-savedata-names-ME1.map"
CTRL_RECEIPT = CTRL / "receipt.json"
OUT_BASE = ROOT / "out/barriers133"

W_NOP          = 0xD503201F
W_DMB_ISHLD    = 0xD50339BF
W_DMB_ISH      = 0xD5033BBF
W_DMB_ISHST    = 0xD5033ABF
W_TBZ_W7_4_P16 = 0x36200087
W_B_P12        = 0x14000003
W_B_P16        = 0x14000004
W_ADD_X7_X28_X16 = 0x8B100387
W_SUB_X26_8    = 0xD100235A
W_STR_X25_STK  = 0xF83A6B99
W_MOV_X25_X26  = 0xAA1A03F9
W_LDR_X25_STK  = 0xF87A6B99


def is_dmb(w: int) -> bool:
    return (w & 0xFFFFF0FF) == 0xD50330BF


def is_ldr_x28_x16(w: int) -> bool:
    if (w & 0x3F20FFE0) == 0x38206B80:
        return ((w >> 22) & 3) in (1, 2, 3)
    return False


def is_str_x28_x16(w: int) -> bool:
    return (w & 0x3F20FFE0) == 0x38206B80 and ((w >> 22) & 3) == 0


def is_ldapr_x7(w: int) -> bool:
    return (w & 0x3FFFFFE0) == 0x38BFC0E0


def is_stlr_x7(w: int) -> bool:
    return (w & 0x3FFFFFE0) == 0x089FFCE0


def is_add_sub_imm_x16_x16(w: int):
    if (w & 0xFF8003FF) == 0x91000210:
        return "add"
    if (w & 0xFF8003FF) == 0xD1000210:
        return "sub"
    return None


def is_add_sub_reg_x16(w: int) -> bool:
    return (w & 0xBF20001F) == 0x8B000010 or (w & 0xBFE0001F) == 0x8B200010


def is_mov_x16_reg(w: int):
    if (w & 0xFFE0FFFF) == 0xAA0003F0:
        return (w >> 16) & 0x1F
    return None


def is_host_ctx_flag_strb(w: int) -> bool:
    if (w & 0xFFC003E0) == 0x390000C0:
        return ((w >> 10) & 0xFFF) in (0x98, 0x99, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E)
    return False


def writes_x25(w: int) -> bool:
    top4 = (w >> 25) & 0xF
    if top4 in (10, 11):
        return (w & 0xFFF00000) == 0xD5300000 and (w & 0x1F) == 25
    if (top4 & 0b0101) == 0b0100:
        if (w & 0x3A000000) == 0x28000000:
            if ((w >> 22) & 1) == 1:
                return (w & 0x1F) == 25 or ((w >> 10) & 0x1F) == 25
            return False
        if (w & 0x3B000000) == 0x39000000 or (w & 0x3B200C00) == 0x38200800 or (w & 0x3B200C00) == 0x38000000:
            if ((w >> 22) & 3) == 0:
                return False
            return (w & 0x1F) == 25
        if (w & 0x3FFFFC00) == 0x089FFC00:
            return False
        return (w & 0x1F) == 25
    return (w & 0x1F) == 25


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_133_corpus_paths():
    receipt = json.loads(CTRL_RECEIPT.read_text())
    expected_sha = {}
    for k, v in receipt["corpus"].items():
        expected_sha[Path(k).name] = v
    paths = {}
    with CTRL_MAP.open("r", errors="replace") as f:
        for line in f:
            if line.startswith("LOAD "):
                lp = line[5:].strip()
                nm = Path(lp).name
                if nm in expected_sha:
                    paths[nm] = Path(lp)
    assert len(paths) == len(expected_sha) == 466, f"Expected 466 corpus objects, got {len(paths)}"
    return paths, expected_sha


def analyze_relocatable_object(raw: bytes):
    """
    Parse ET_REL ELF64 AArch64 object; return (.text sh_offset, .text sh_size,
    rela_offsets set, stack_patches list, corpus_patches list).
    Each patch is (sec_off, file_off, old_word, category).
    """
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    assert h[0][:6] == b"\x7fELF\x02\x01" and h[1] == 1 and h[2] == 183
    shoff = h[6]
    shsize, shnum, shstr = h[11:14]
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * shsize) for i in range(shnum)]
    ns = sections[shstr]
    names = raw[ns[4] : ns[4] + ns[5]]
    cstr = lambda buf, idx: buf[idx : buf.index(0, idx)].decode("ascii", errors="replace")

    text_idx = None
    text_sec = None
    rela_text_offsets = set()
    mapping_syms = []
    fn_entries = []

    for idx, s in enumerate(sections):
        nm = cstr(names, s[0])
        if nm == ".text":
            text_idx = idx
            text_sec = s
    if text_sec is None or text_sec[5] == 0:
        return 0, 0, set(), [], []

    for idx, s in enumerate(sections):
        nm = cstr(names, s[0])
        if s[1] == 4 and s[7] == text_idx:  # SHT_RELA targeting .text
            for off in range(s[4], s[4] + s[5], s[9]):
                r_offset, r_info, r_addend = struct.unpack_from("<QQq", raw, off)
                rela_text_offsets.add(r_offset)
        elif s[1] == 2:  # SHT_SYMTAB
            st = sections[s[6]]
            strings = raw[st[4] : st[4] + st[5]]
            for off in range(s[4], s[4] + s[5], s[9]):
                n_off, info, other, shndx, val, size = struct.unpack_from("<IBBHQQ", raw, off)
                if shndx != text_idx or not n_off:
                    continue
                b0 = strings[n_off]
                if b0 == 36:  # '$'
                    b1 = strings[n_off + 1]
                    if b1 == 120:
                        mapping_syms.append((val, True))
                    elif b1 == 100:
                        mapping_syms.append((val, False))
                elif b0 == 95 and strings[n_off : n_off + 6] == b"_fn_0x":
                    if (info >> 4) in (1, 2):
                        fn_entries.append((val, cstr(strings, n_off)))

    mapping_syms.sort()
    fn_entries.sort()
    map_vas = [m[0] for m in mapping_syms]
    fn_vas = [f[0] for f in fn_entries]

    text_off, text_sz = text_sec[4], text_sec[5]

    def get_word(off: int) -> int:
        return struct.unpack_from("<I", raw, text_off + off)[0]

    fn_rbp_proof = {}

    def check_fn_rbp_proven(fi: int):
        if fi in fn_rbp_proof:
            return fn_rbp_proof[fi]
        if fi < 0 or fi >= len(fn_entries):
            return False
        f_start = fn_entries[fi][0]
        f_end = fn_entries[fi + 1][0] if fi + 1 < len(fn_entries) else text_sz
        pro_mov_va = -1
        scan_hi = min(f_end, f_start + 128)
        for va in range(f_start, scan_hi - 8, 4):
            if (
                get_word(va) == W_SUB_X26_8
                and get_word(va + 4) == W_STR_X25_STK
                and get_word(va + 8) == W_MOV_X25_X26
            ):
                pro_mov_va = va + 8
                break
        if pro_mov_va == -1:
            fn_rbp_proof[fi] = False
            return False

        mi = bisect.bisect_right(map_vas, f_start) - 1
        nm = len(mapping_syms)
        va = f_start
        while va < f_end:
            while mi + 1 < nm and map_vas[mi + 1] <= va:
                mi += 1
            if mi >= 0 and not mapping_syms[mi][1]:
                va = map_vas[mi + 1] if mi + 1 < nm else f_end
                continue
            w = get_word(va)
            if va != pro_mov_va and w != W_LDR_X25_STK and writes_x25(w):
                fn_rbp_proof[fi] = False
                return False
            va += 4
        fn_rbp_proof[fi] = True
        return True

    stack_patches = []
    corpus_patches = []

    mi = 0
    nm = len(mapping_syms)
    fi = 0
    nf = len(fn_entries)

    off = 0
    while off < text_sz:
        while mi + 1 < nm and map_vas[mi + 1] <= off:
            mi += 1
        if mi >= 0 and not mapping_syms[mi][1]:
            off = map_vas[mi + 1] if mi + 1 < nm else text_sz
            continue
        w = get_word(off)
        if is_dmb(w):
            assert off not in rela_text_offsets, f"Relocation at DMB offset 0x{off:x}!"
            while fi + 1 < nf and fn_vas[fi + 1] <= off:
                fi += 1

            # Determine category
            is_diamond = False
            cat = "corpus_dmb"
            if w == W_DMB_ISHLD and off >= 8 and off + 12 < text_sz:
                if (
                    get_word(off - 8) == W_TBZ_W7_4_P16
                    and is_ldr_x28_x16(get_word(off - 4))
                    and get_word(off + 4) in (W_B_P12, W_B_P16)
                    and get_word(off + 8) == W_ADD_X7_X28_X16
                    and is_ldapr_x7(get_word(off + 12))
                ):
                    is_diamond = True
                    cat = "tso_diamond_slow_dmb_ishld"
            elif w == W_DMB_ISH and off >= 4 and off + 16 < text_sz:
                if (
                    get_word(off - 4) == W_TBZ_W7_4_P16
                    and is_str_x28_x16(get_word(off + 4))
                    and get_word(off + 8) in (W_B_P12, W_B_P16)
                    and get_word(off + 12) == W_ADD_X7_X28_X16
                    and is_stlr_x7(get_word(off + 16))
                ):
                    is_diamond = True
                    cat = "tso_diamond_slow_dmb_ish"

            is_accredited_stack = False
            if not is_diamond:
                if w == W_DMB_ISH and off + 4 < text_sz and is_host_ctx_flag_strb(get_word(off + 4)):
                    cat = "uncond_host_ctx_flag_strb_dmb"
                else:
                    access_kind = None
                    addr_end = off
                    if w == W_DMB_ISHLD and off >= 4 and is_ldr_x28_x16(get_word(off - 4)):
                        access_kind = "load"
                        addr_end = off - 4
                    elif w == W_DMB_ISH and off + 4 < text_sz and is_str_x28_x16(get_word(off + 4)):
                        access_kind = "store"
                        addr_end = off
                    if access_kind is not None:
                        base_reg = None
                        disp_kind = "zero"
                        has_var_idx = False
                        for back in range(1, 5):
                            pva = addr_end - back * 4
                            if pva < 0:
                                break
                            pw = get_word(pva)
                            r = is_mov_x16_reg(pw)
                            if r is not None:
                                base_reg = r
                                break
                            ak = is_add_sub_imm_x16_x16(pw)
                            if ak is not None:
                                disp_kind = ak
                                continue
                            if is_add_sub_reg_x16(pw):
                                has_var_idx = True
                                continue
                            break
                        if base_reg == 26 and not has_var_idx:
                            is_accredited_stack = True
                            cat = f"uncond_stack_rsp_{disp_kind}"
                        elif base_reg == 25 and not has_var_idx and check_fn_rbp_proven(fi):
                            is_accredited_stack = True
                            cat = f"uncond_stack_rbp_proven_{disp_kind}"

            entry = (off, text_off + off, w, cat)
            corpus_patches.append(entry)
            if is_accredited_stack:
                stack_patches.append(entry)
        off += 4

    return text_off, text_sz, rela_text_offsets, stack_patches, corpus_patches


def main():
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    paths, expected_sha = get_133_corpus_paths()

    stack_dir = OUT_BASE / "stack"
    corpus_dir = OUT_BASE / "corpus"
    (stack_dir / "objects").mkdir(parents=True, exist_ok=True)
    (corpus_dir / "objects").mkdir(parents=True, exist_ok=True)

    stack_receipts = []
    stack_unchanged = []
    corpus_receipts = []
    corpus_unchanged = []

    stack_total = 0
    corpus_total = 0
    stack_opcodes = collections.Counter()
    corpus_opcodes = collections.Counter()

    nop_bytes = struct.pack("<I", W_NOP)

    with (
        gzip.open(stack_dir / "offsets.tsv.gz", "wt", encoding="utf-8") as f_stk,
        gzip.open(corpus_dir / "offsets.tsv.gz", "wt", encoding="utf-8") as f_crp,
    ):
        hdr = "object\tsection\tsec_offset_hex\tfile_offset_hex\told_word_hex\tnew_word_hex\tcategory\n"
        f_stk.write(hdr)
        f_crp.write(hdr)

        for name in sorted(paths.keys()):
            orig_path = paths[name]
            raw = orig_path.read_bytes()
            orig_sha = sha256_bytes(raw)
            assert orig_sha == expected_sha[name], f"133 corpus hash mismatch for {name}"

            text_off, text_sz, _, stk_p, crp_p = analyze_relocatable_object(raw)

            # Stack variant
            if stk_p:
                buf = bytearray(raw)
                op_cnt = collections.Counter()
                for sec_off, file_off, old_w, cat in stk_p:
                    buf[file_off : file_off + 4] = nop_bytes
                    op_cnt[f"0x{old_w:08x}"] += 1
                    stack_opcodes[f"0x{old_w:08x}"] += 1
                    f_stk.write(f"{name}\t.text\t0x{sec_off:x}\t0x{file_off:x}\t0x{old_w:08x}\t0x{W_NOP:08x}\t{cat}\n")
                out_obj = stack_dir / "objects" / name
                out_bytes = bytes(buf)
                out_obj.write_bytes(out_bytes)
                assert len(out_bytes) == len(raw)
                stack_total += len(stk_p)
                stack_receipts.append({
                    "object": name,
                    "original_133_path": str(orig_path),
                    "original_133_sha256": orig_sha,
                    "transformed_path": f"out/barriers133/stack/objects/{name}",
                    "transformed_sha256": sha256_bytes(out_bytes),
                    "bytes": len(out_bytes),
                    "section": ".text",
                    "section_file_offset": f"0x{text_off:x}",
                    "section_size": text_sz,
                    "patched_count": len(stk_p),
                    "old_opcode_counts": dict(op_cnt),
                    "new_opcode": f"0x{W_NOP:08x}",
                })
            else:
                stack_unchanged.append({
                    "object": name,
                    "original_133_path": str(orig_path),
                    "original_133_sha256": orig_sha,
                    "bytes": len(raw),
                    "patched_count": 0,
                })

            # Corpus variant
            if crp_p:
                buf = bytearray(raw)
                op_cnt = collections.Counter()
                for sec_off, file_off, old_w, cat in crp_p:
                    buf[file_off : file_off + 4] = nop_bytes
                    op_cnt[f"0x{old_w:08x}"] += 1
                    corpus_opcodes[f"0x{old_w:08x}"] += 1
                    f_crp.write(f"{name}\t.text\t0x{sec_off:x}\t0x{file_off:x}\t0x{old_w:08x}\t0x{W_NOP:08x}\t{cat}\n")
                out_obj = corpus_dir / "objects" / name
                out_bytes = bytes(buf)
                out_obj.write_bytes(out_bytes)
                assert len(out_bytes) == len(raw)
                corpus_total += len(crp_p)
                corpus_receipts.append({
                    "object": name,
                    "original_133_path": str(orig_path),
                    "original_133_sha256": orig_sha,
                    "transformed_path": f"out/barriers133/corpus/objects/{name}",
                    "transformed_sha256": sha256_bytes(out_bytes),
                    "bytes": len(out_bytes),
                    "section": ".text",
                    "section_file_offset": f"0x{text_off:x}",
                    "section_size": text_sz,
                    "patched_count": len(crp_p),
                    "old_opcode_counts": dict(op_cnt),
                    "new_opcode": f"0x{W_NOP:08x}",
                })
            else:
                corpus_unchanged.append({
                    "object": name,
                    "original_133_path": str(orig_path),
                    "original_133_sha256": orig_sha,
                    "bytes": len(raw),
                    "patched_count": 0,
                })

    # Verify exact match with compose-stack.json and compose-corpus.json!
    c_stk = json.loads((OUT_BASE / "compose-stack.json").read_text())
    c_crp = json.loads((OUT_BASE / "compose-corpus.json").read_text())
    assert stack_total == c_stk["counts"]["selected_dmb_to_nop"], (
        f"Stack count mismatch: {stack_total} != {c_stk['counts']['selected_dmb_to_nop']}"
    )
    assert corpus_total == c_crp["counts"]["selected_dmb_to_nop"], (
        f"Corpus count mismatch: {corpus_total} != {c_crp['counts']['selected_dmb_to_nop']}"
    )

    for vname, vdir, recs, unch, tot, ops in [
        ("barriers133-stack-dmb", stack_dir, stack_receipts, stack_unchanged, stack_total, stack_opcodes),
        ("barriers133-all-corpus-dmb", corpus_dir, corpus_receipts, corpus_unchanged, corpus_total, corpus_opcodes),
    ]:
        manifest = {
            "task": "T1730 (Objetos experimentales DMB del 133)",
            "variant_id": vname,
            "generated_utc": now_utc,
            "receipt_kind": "BINARY_TRANSFORM_DMB_TO_NOP_NOT_COMPILE_RECEIPT",
            "global_provenance_pass": False,
            "base_nro_id": "133",
            "base_receipt_path": "out/133-savedata-names-prepared/receipt.json",
            "transformed_objects_count": len(recs),
            "unchanged_corpus_objects_count": len(unch),
            "total_patched_instructions": tot,
            "old_opcode_totals": dict(ops),
            "new_opcode": f"0x{W_NOP:08x}",
            "offsets_manifest_path": f"out/barriers133/{vdir.name}/offsets.tsv.gz",
            "offsets_manifest_sha256": sha256_file(vdir / "offsets.tsv.gz"),
            "transformed_objects": recs,
            "unchanged_corpus_objects": unch,
        }
        rp = vdir / "transform-receipts.json"
        rp.write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"[{vname}] objects={len(recs)} unchanged={len(unch)} patched={tot} ops={dict(ops)} receipts_sha={sha256_file(rp)}", flush=True)


if __name__ == "__main__":
    main()
