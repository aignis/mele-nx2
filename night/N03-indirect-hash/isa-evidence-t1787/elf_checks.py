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

dump(OUT / "guards.json", {"address":hex(guardaddr), "readonly_zero":True,"proofs":guard_proofs})
