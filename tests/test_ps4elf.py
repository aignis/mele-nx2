#!/usr/bin/env python3
"""Regression test for the PS4 SELF/ELF tools using a synthetic container.

No game data: the fixture is built in memory with the same structure as a real PS4
SELF (header + block table + embedded ELF + SCE dynamic table + strtab/symtab), so the
parsers cannot silently regress.

Run: python tests/test_ps4elf.py
"""

from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import extract_self  # noqa: E402
import ps4elf  # noqa: E402

SELF_MAGIC = 0x1D3D154F
DT = ps4elf.DT

ELF_OFF = 0x60
DYN_DATA_OFF = 0x200
DYN_DATA_SIZE = 0x400
DYN_OFF = 0x400
CODE_OFF = 0x1000


def build_fixture() -> bytes:
    # --- string table -------------------------------------------------------
    strtab = bytearray(b"\0")
    offsets: dict[str, int] = {}

    def add_string(s: str) -> int:
        offsets[s] = len(strtab)
        strtab.extend(s.encode() + b"\0")
        return offsets[s]

    mod1 = add_string("libSceGnm.prx")
    mod2 = add_string("libScePad.prx")
    nid1 = add_string("g5M6Yk9H0jA")
    nid2 = add_string("AbCdEfGhIjK")
    imp1 = add_string("g5M6Yk9H0jA#Z#a")
    imp2 = add_string("AbCdEfGhIjK#Z#a")
    strtab_off = DYN_DATA_OFF + 0x18  # value 0x18 in the dynamic table

    # --- symbol table: [null, 2 imports, 1 export] --------------------------
    def sym(st_name: int, shndx: int) -> bytes:
        return struct.pack("<IBBHQQ", st_name, 0x12, 0, shndx, 0, 0)

    symtab = sym(0, 0) + sym(imp1, 0) + sym(imp2, 0) + sym(nid1, 1)
    symtab_off = DYN_DATA_OFF + 0x100  # value 0x100

    # --- dynamic table ------------------------------------------------------
    entries: list[tuple[int, int]] = [
        (DT["SCE_FINGERPRINT"], 0),
        (DT["SCE_STRTAB"], 0x18),
        (DT["SCE_STRSZ"], len(strtab)),
        (DT["SCE_SYMTAB"], 0x100),
        (DT["SCE_SYMENT"], 24),
        (DT["SCE_SYMTABSZ"], len(symtab)),
        (DT["SCE_NEEDED_MODULE"], mod1 | (1 << 32) | (1 << 40) | (1 << 48)),
        (DT["SCE_NEEDED_MODULE"], mod2 | (1 << 32) | (1 << 40) | (2 << 48)),
        (DT["SCE_IMPORT_LIB"], mod1 | (1 << 32) | (3 << 48)),
        (DT["SCE_IMPORT_LIB"], mod2 | (1 << 32) | (4 << 48)),
        (DT["SCE_RELASZ"], 48),
        (DT["SCE_PLTRELSZ"], 24),
        (DT["NULL"], 0),
    ]
    dyn = b"".join(struct.pack("<qQ", t, v) for t, v in entries)

    # --- embedded ELF -------------------------------------------------------
    phdrs = [
        # type, flags, offset, vaddr, paddr, filesz, memsz, align
        (0x1, 5, CODE_OFF, 0x0, 0, 0x100, 0x100, 0x1000),          # PT_LOAD
        (0x61000000, 4, DYN_DATA_OFF, 0x0, 0, DYN_DATA_SIZE, 0x0, 0x10),  # DYNLIBDATA
        (0x2, 6, DYN_OFF, 0x0, 0, len(dyn), len(dyn), 0x8),         # PT_DYNAMIC
    ]
    ehdr = bytearray(64)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4], ehdr[5], ehdr[6] = 2, 1, 1
    struct.pack_into("<HHI", ehdr, 16, 0xFE10, 62, 1)   # e_type, e_machine, e_version
    struct.pack_into("<Q", ehdr, 24, 0x80)              # e_entry
    struct.pack_into("<Q", ehdr, 32, 64)                # e_phoff
    struct.pack_into("<HHHHHH", ehdr, 52, 64, 56, len(phdrs), 0, 0, 0)
    phdr_bytes = b"".join(struct.pack("<IIQQQQQQ", *p) for p in phdrs)

    total = max(CODE_OFF + 0x100, DYN_DATA_OFF + DYN_DATA_SIZE, DYN_OFF + len(dyn), ELF_OFF + 64 + len(phdr_bytes))
    buf = bytearray(total)

    # --- SELF header + block table -----------------------------------------
    struct.pack_into("<IBBBBBBHHHIIHHI", buf, 0,
                     SELF_MAGIC, 0, 1, 1, 18, 1, 1, 0, 0x480, 0x470, total, 0, 2, 0x22, 0)
    struct.pack_into("<QQQQ", buf, 0x20, (1 << 20) | 1, CODE_OFF, 0x100, 0x100)     # block 0
    struct.pack_into("<QQQQ", buf, 0x40, (8 << 20) | 4, DYN_DATA_OFF, DYN_DATA_SIZE, 0)  # block 1

    buf[ELF_OFF:ELF_OFF + 64] = ehdr
    buf[ELF_OFF + 64:ELF_OFF + 64 + len(phdr_bytes)] = phdr_bytes
    buf[strtab_off:strtab_off + len(strtab)] = strtab
    buf[symtab_off:symtab_off + len(symtab)] = symtab
    buf[DYN_OFF:DYN_OFF + len(dyn)] = dyn
    buf[CODE_OFF:CODE_OFF + 4] = b"\x55\x48\x89\xe5"
    return bytes(buf)


def test_reader(path: Path) -> None:
    exe = ps4elf.PS4Executable(path)
    r = exe.rep
    assert r.self_header["format"] == "SELF", r.self_header
    assert len(r.blocks) == 2, r.blocks
    assert r.e_type == 0xFE10 and r.e_entry == 0x80
    assert r.dyn_entries == 13, r.dyn_entries
    assert [m["name"] for m in r.needed_modules] == ["libSceGnm.prx", "libScePad.prx"], r.needed_modules
    assert [l["name"] for l in r.import_libs] == ["libSceGnm.prx", "libScePad.prx"], r.import_libs
    assert r.symbols_total == 4, r.symbols_total
    assert r.nids == ["AbCdEfGhIjK", "g5M6Yk9H0jA"], r.nids
    assert r.rela_entries == 2 and r.jmprel_entries == 1
    print("reader ok:", r.counts())


def test_extract(src: Path, dst: Path) -> None:
    res = extract_self.extract(src, dst)
    assert res.dynamic_ok, res.warnings
    assert res.output_size > 0
    again = ps4elf.PS4Executable(dst)
    assert again.rep.dyn_offset == DYN_OFF, hex(again.rep.dyn_offset)
    assert again.rep.nids == ["AbCdEfGhIjK", "g5M6Yk9H0jA"]
    assert len(again.rep.import_libs) == 2
    print("extract ok:", hex(res.dynamic_offset), res.matches)


def main() -> int:
    data = build_fixture()
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "fixture.self"
        src.write_bytes(data)
        test_reader(src)
        test_extract(src, Path(td) / "fixture.elf")
    print("all tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
