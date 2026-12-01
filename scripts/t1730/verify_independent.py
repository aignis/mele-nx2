#!/usr/bin/env python3
"""
T1730: Independent byte-level verifier for barriers133/stack and barriers133/corpus.
Does NOT share code with generate_objects.py. Independently checks:
1. Original 133 .o SHA256 matches accredited 133 receipt.json.
2. Transformed .o SHA256 and exact file size match transform-receipts.json.
3. Every listed offset in offsets.tsv.gz lies inside .text, has no .rela.text relocation,
   contained an exact AArch64 DMB encoding in original, and became NOP (0xd503201f).
4. Reconstructing expected bytes from original + offsets.tsv.gz matches transformed .o
   100% byte-for-byte (proving ZERO changes to headers, symbols, relocations, .me1.cpuabi,
   LSE, acquire-release, exclusives, or any non-authorized byte).
"""
import collections
import datetime
import gzip
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
CTRL_RECEIPT = ROOT / "out/133-savedata-names-prepared/receipt.json"
OUT_BASE = ROOT / "out/barriers133"
W_NOP = 0xD503201F
NOP_BYTES = struct.pack("<I", W_NOP)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_text_and_relas(raw: bytes):
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    assert h[0][:6] == b"\x7fELF\x02\x01" and h[1] == 1 and h[2] == 183
    shoff = h[6]
    shsize, shnum, shstr = h[11:14]
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * shsize) for i in range(shnum)]
    ns = sections[shstr]
    names = raw[ns[4] : ns[4] + ns[5]]
    cstr = lambda buf, idx: buf[idx : buf.index(0, idx)].decode("ascii", errors="replace")

    text_idx = None
    text_off = text_sz = 0
    for idx, s in enumerate(sections):
        if cstr(names, s[0]) == ".text":
            text_idx = idx
            text_off, text_sz = s[4], s[5]
            break
    assert text_idx is not None
    rela_offs = set()
    for s in sections:
        if s[1] == 4 and s[7] == text_idx:
            for off in range(s[4], s[4] + s[5], s[9]):
                r_offset = struct.unpack_from("<Q", raw, off)[0]
                rela_offs.add(r_offset)
    return text_off, text_sz, rela_offs


def verify_variant(variant_name: str):
    vdir = OUT_BASE / variant_name
    rec_path = vdir / "transform-receipts.json"
    off_path = vdir / "offsets.tsv.gz"
    rec = json.loads(rec_path.read_text())
    ctrl_corpus = {Path(k).name: v for k, v in json.loads(CTRL_RECEIPT.read_text())["corpus"].items()}

    assert rec["receipt_kind"] == "BINARY_TRANSFORM_DMB_TO_NOP_NOT_COMPILE_RECEIPT"
    assert rec["global_provenance_pass"] is False
    assert sha256_file(off_path) == rec["offsets_manifest_sha256"]

    # Load all authorized offsets from offsets.tsv.gz grouped by object
    by_obj = collections.defaultdict(list)
    total_rows = 0
    with gzip.open(off_path, "rt", encoding="utf-8") as f:
        hdr = f.readline().strip()
        assert hdr == "object\tsection\tsec_offset_hex\tfile_offset_hex\told_word_hex\tnew_word_hex\tcategory"
        for line in f:
            obj, sec, sec_off_s, file_off_s, old_w_s, new_w_s, cat = line.rstrip("\n").split("\t")
            assert sec == ".text"
            new_w = int(new_w_s, 16)
            old_w = int(old_w_s, 16)
            assert new_w == W_NOP
            assert (old_w & 0xFFFFF0FF) == 0xD50330BF, f"Non-DMB old word {old_w_s} in {obj}"
            by_obj[obj].append((int(sec_off_s, 16), int(file_off_s, 16), old_w))
            total_rows += 1

    assert total_rows == rec["total_patched_instructions"]

    verified_transformed = 0
    verified_unchanged = 0
    total_bytes_verified = 0
    total_patches_verified = 0

    for entry in rec["transformed_objects"]:
        name = entry["object"]
        orig_p = Path(entry["original_133_path"])
        trans_p = ROOT / entry["transformed_path"]
        orig_b = orig_p.read_bytes()
        trans_b = trans_p.read_bytes()

        assert sha256_bytes(orig_b) == entry["original_133_sha256"] == ctrl_corpus[name]
        assert sha256_bytes(trans_b) == entry["transformed_sha256"]
        assert len(orig_b) == len(trans_b) == entry["bytes"]

        text_off, text_sz, rela_offs = parse_text_and_relas(orig_b)
        patches = by_obj[name]
        assert len(patches) == entry["patched_count"]

        recon = bytearray(orig_b)
        seen_offs = set()
        for sec_off, file_off, old_w in patches:
            assert sec_off not in seen_offs
            seen_offs.add(sec_off)
            assert 0 <= sec_off <= text_sz - 4 and (sec_off % 4) == 0
            assert file_off == text_off + sec_off
            assert sec_off not in rela_offs, f"Patch hits relocation in {name} at 0x{sec_off:x}"
            actual_old = struct.unpack_from("<I", orig_b, file_off)[0]
            assert actual_old == old_w
            recon[file_off : file_off + 4] = NOP_BYTES

        # Exact byte-for-byte identity outside authorized offsets!
        assert bytes(recon) == trans_b, f"Unauthorized byte diff detected in {name}!"
        verified_transformed += 1
        total_bytes_verified += len(trans_b)
        total_patches_verified += len(patches)

    for entry in rec["unchanged_corpus_objects"]:
        name = entry["object"]
        assert name not in by_obj
        assert sha256_file(Path(entry["original_133_path"])) == entry["original_133_sha256"] == ctrl_corpus[name]
        verified_unchanged += 1

    assert verified_transformed + verified_unchanged == 466
    assert total_patches_verified == total_rows

    res = {
        "task": "T1730 (Verificador independiente binario DMB->NOP)",
        "variant_id": rec["variant_id"],
        "verified_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "PASS",
        "verified_transformed_objects": verified_transformed,
        "verified_unchanged_objects": verified_unchanged,
        "total_corpus_objects_accounted": verified_transformed + verified_unchanged,
        "total_patches_verified": total_patches_verified,
        "total_transformed_bytes_checked": total_bytes_verified,
        "unauthorized_byte_diffs": 0,
        "relocation_collisions": 0,
        "non_dmb_words_modified": 0,
        "headers_symbols_relocs_preserved_exact": True,
        "transform_receipts_sha256": sha256_file(rec_path),
        "offsets_manifest_sha256": rec["offsets_manifest_sha256"],
    }
    out_p = vdir / "verify-result.json"
    out_p.write_text(json.dumps(res, indent=2) + "\n")
    print(f"[VERIFY {variant_name}] PASS: transformed={verified_transformed}, unchanged={verified_unchanged}, patches={total_patches_verified}, unauthorized_diffs=0", flush=True)


if __name__ == "__main__":
    variants = sys.argv[1:] if len(sys.argv) > 1 else ["stack", "corpus"]
    for v in variants:
        verify_variant(v)
