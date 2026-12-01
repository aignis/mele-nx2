#!/usr/bin/env python3
"""Switch 2 NRO/ELF compatibility checker.

Takes one or more ``.nro`` / ``.elf`` files and checks the properties that
distinguish a valid Switch 2 (libounce + kaiHEN) build from a Switch 1
(libnx) build:

* ELF ``ET_DYN`` (PIE) with ``.relr.dyn`` / ``DT_RELR`` relocations;
* CPU ``cortex-a78c`` in the build attributes/notes *when readable* (an
  ``.elf`` keeps the DWARF/attributes; a stripped ``.nro`` does not);
* libounce build (the ``OUN0`` OunceInfo block with platform 2 in the NRO, or
  ``__ounce_platform`` / ``ounce*`` symbols in the ELF);
* linked with ``-lkaihen`` (kaihen symbols in the ELF; the kaiHEN JIT SVC
  fingerprint or ``kaihen`` strings in the stripped NRO).  In an ELF that does
  not reference the kaiHEN JIT, a missing ``-lkaihen`` is a ``SKIP``, not a
  ``FAIL``;
* NACP metadata (exact match via ``--title`` / ``--author`` / ``--version``,
  or, by default, presence + printable-ASCII format only).

Each check prints ``PASS`` / ``FAIL`` / ``SKIP`` with the property and the
value actually found.  The process exits non-zero if any file has a ``FAIL``.
``SKIP`` is used when a property cannot be read from that container (CPU and
kaihen symbols are stripped from an NRO; the NACP only exists in an NRO).

The reference artifact is ``dist/probe.nro`` (the only one known to boot on the
console); it was built with ``libounce/switch2_rules`` and ``-lkaihen``.

Deterministic and dependency-free (stdlib only).
"""

import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

# --- ELF constants -----------------------------------------------------------
ET_DYN = 3
EM_AARCH64 = 183
PT_DYNAMIC = 2
DT_RELR = 0x24
DT_RELRSZ = 0x23
DT_RELRENT = 0x25
DT_FLAGS_1 = 0x6FFFFFFB
DF_1_PIE = 0x08000000
SHT_SYMTAB = 2
SHT_STRTAB = 3
SHT_DYNSYM = 11
SHN_UNDEF = 0

# --- NRO constants -----------------------------------------------------------
NRO_MAGIC = b"NRO0"
NRO_PREAMBLE = b"HOMEBREW"
ASSET_MAGIC = b"ASET"
OUNCE_MAGIC = b"OUN0"
SWITCH2_PLATFORM = 2

# Register encoding with the direction bit (MRS/MSR) and Rt masked out.
ALLOWED_SYSREGS = {
    0xD51BE020: "cntpct_el0", 0xD51BE000: "cntfrq_el0",
    0xD51B4200: "nzcv", 0xD51B4400: "fpcr", 0xD51B4420: "fpsr",
    0xD51BD040: "tpidr_el0", 0xD51BD060: "tpidrro_el0",
}
SYSREG_NAMES = {0xD51BE040: "cntvct_el0", 0xD51B0020: "ctr_el0",
                0xD51B00E0: "dczid_el0", 0xD5180000: "midr_el1"}
# Read-only cache description registers occur in libnx/libounce and the
# console-tested probe.nro. Their MSR encodings remain forbidden.
READ_ONLY_SYSREGS = {0xD51B0020: "ctr_el0", 0xD51B00E0: "dczid_el0"}


def _check_nro_sysregs(data, image_size, segment):
    """Scan aligned MRS/MSR register instructions in the NRO text segment.

    Text may include literal data; matches are conservative, not proof of execution.
    """
    off, size = segment
    if off % 4 or size % 4 or not size or off + size > min(image_size, len(data)):
        return _fail("sysregs", "invalid text segment offset=0x%x size=0x%x" % (off, size))
    bad = []
    count = 0
    view = memoryview(data)[off:off + size]
    for i, (word,) in enumerate(struct.iter_unpack("<I", view)):
        if word & 0xFFF00000 not in (0xD5300000, 0xD5100000):
            continue
        reg = word & 0xFFDFFFE0
        # Switch 2 libounce uses software TLS; hardware TPIDR_EL0 reads are
        # incompatible even though the register's write encoding stays allowed.
        bad_hardware_tls = reg == 0xD51BD040 and bool(word & 0x00200000)
        if bad_hardware_tls or (reg not in ALLOWED_SYSREGS and not (word & 0x00200000 and reg in READ_ONLY_SYSREGS)):
            count += 1
            if len(bad) < 12:
                bad.append("%s %s at 0x%x (0x%08x)" % (
                    "mrs" if word & 0x00200000 else "msr",
                    "tpidr_el0" if bad_hardware_tls else SYSREG_NAMES.get(reg, "sysreg=0x%08x" % reg), off + i * 4, word))
    if count:
        return _fail("sysregs", "%d disallowed MRS/MSR in text: %s; text may contain data" %
                     (count, "; ".join(bad)))
    return _pass("sysregs", "no disallowed MRS/MSR in aligned text words (data may be embedded)")

# kaiHEN's Switch 2 JIT map SVC: ``mov w0, #0xfdf2`` (__nx_jit_map_code prologue).
KAIHEN_JIT_SVC = bytes.fromhex("40be9f52")

KAIHEN_SYMBOL_RE = re.compile(r"kaihen|kaiHEN|__nx_jit_|kaihenJitPublishRanges")

VERDICTS = ("PASS", "FAIL", "SKIP")


class Finding:
    """One check result: a property, a verdict and the value found."""

    __slots__ = ("name", "verdict", "detail")

    def __init__(self, name, verdict, detail=""):
        assert verdict in VERDICTS, verdict
        self.name = name
        self.verdict = verdict
        self.detail = detail

    def ok(self):
        return self.verdict != "FAIL"


def _fail(name, detail):
    return Finding(name, "FAIL", detail)


def _pass(name, detail):
    return Finding(name, "PASS", detail)


def _skip(name, detail):
    return Finding(name, "SKIP", detail)


# --- ELF parsing -------------------------------------------------------------

def _read_elf(path):
    """Return (data, header, sections, symbols, dynamic_tags).

    ``header`` holds e_type/e_machine/e_phoff/e_phnum/e_phentsize/e_shentsize/
    e_shnum/e_shstrndx.  ``sections`` is a list of section dicts.
    ``symbols`` is a list of symbol names.  ``dynamic_tags`` is a dict
    {tag: value} parsed from PT_DYNAMIC (empty if none).
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ValueError("%s: not an ELF file" % path)
    if data[4] != 2 or data[5] != 1:
        raise ValueError("%s: expected little-endian ELF64" % path)

    e_type = struct.unpack_from("<H", data, 0x10)[0]
    e_machine = struct.unpack_from("<H", data, 0x12)[0]
    e_phoff = struct.unpack_from("<Q", data, 0x20)[0]
    e_phentsize = struct.unpack_from("<H", data, 0x36)[0]
    e_phnum = struct.unpack_from("<H", data, 0x38)[0]
    e_shoff = struct.unpack_from("<Q", data, 0x28)[0]
    e_shentsize = struct.unpack_from("<H", data, 0x3A)[0]
    e_shnum = struct.unpack_from("<H", data, 0x3C)[0]
    e_shstrndx = struct.unpack_from("<H", data, 0x3E)[0]

    header = {
        "type": e_type,
        "machine": e_machine,
        "phoff": e_phoff,
        "phentsize": e_phentsize,
        "phnum": e_phnum,
        "shentsize": e_shentsize,
        "shnum": e_shnum,
        "shstrndx": e_shstrndx,
    }

    # Program headers -> dynamic segment.
    dynamic_tags = {}
    if e_phoff and e_phentsize and e_phnum:
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize
            if off + 0x38 > len(data):
                break
            p_type, _flags, p_offset, _vaddr, _paddr, p_filesz = struct.unpack_from(
                "<IIQQQQ", data, off
            )
            if p_type == PT_DYNAMIC and p_offset + p_filesz <= len(data):
                for d in range(0, p_filesz - 15, 16):
                    tag, val = struct.unpack_from("<QQ", data, p_offset + d)
                    dynamic_tags[tag] = val
                    if tag == 0:
                        break
                break

    # Sections.
    sections = []
    if e_shoff and e_shentsize and e_shnum and e_shnum < 0x10000:
        for i in range(e_shnum):
            off = e_shoff + i * e_shentsize
            if off + 0x40 > len(data):
                break
            name_off, sh_type, _flags, _addr, sh_offset, sh_size, sh_link, _info, _align, sh_entsize = (
                struct.unpack_from("<IIQQQQIIQQ", data, off)
            )
            sections.append({
                "name_off": name_off,
                "type": sh_type,
                "offset": sh_offset,
                "size": sh_size,
                "link": sh_link,
                "entsize": sh_entsize,
            })

    def _cstr(blob, off):
        end = blob.find(b"\x00", off)
        if end < 0:
            end = len(blob)
        return blob[off:end]

    # Section names.
    shstr_data = b""
    if e_shstrndx < len(sections):
        sh = sections[e_shstrndx]
        shstr_data = data[sh["offset"]:sh["offset"] + sh["size"]]

    def sec_name(s):
        return _cstr(shstr_data, s["name_off"]).decode("utf-8", "replace")

    # Symbol names (from .symtab, falling back to .dynsym): defined symbols
    # plus the set of undefined references (used to detect "uses the JIT but
    # did not link -lkaihen").
    symbol_names = []
    undef_names = []
    for want_type in (SHT_SYMTAB, SHT_DYNSYM):
        for s in sections:
            if s["type"] != want_type:
                continue
            if s["link"] >= len(sections):
                continue
            strtab = sections[s["link"]]
            if strtab["type"] != SHT_STRTAB:
                continue
            str_data = data[strtab["offset"]:strtab["offset"] + strtab["size"]]
            sym_data = data[s["offset"]:s["offset"] + s["size"]]
            entsize = s["entsize"] or 24
            for off in range(0, len(sym_data) - entsize + 1, entsize):
                st_name, _info, _other, st_shndx = struct.unpack_from("<IBBH", sym_data, off)
                name = _cstr(str_data, st_name).decode("utf-8", "replace")
                if not name:
                    continue
                if st_shndx == SHN_UNDEF:
                    undef_names.append(name)
                else:
                    symbol_names.append(name)
            break

    return data, header, sections, symbol_names, undef_names, dynamic_tags, sec_name


# --- NRO parsing -------------------------------------------------------------

def _read_nro(data):
    """Return (size_field, segments, nacp_bytes) parsed from an NRO."""
    if len(data) < 0x80 or data[0x10:0x14] != NRO_MAGIC:
        raise ValueError("not an NRO (missing NRO0 magic at 0x10)")
    size = struct.unpack_from("<I", data, 0x18)[0]
    segments = []
    for i in range(3):
        file_off = struct.unpack_from("<I", data, 0x20 + i * 8)[0]
        seg_size = struct.unpack_from("<I", data, 0x24 + i * 8)[0]
        segments.append((file_off, seg_size))

    nacp = b""
    if size + 0x38 <= len(data) and data[size:size + 4] == ASSET_MAGIC:
        nacp_off = struct.unpack_from("<Q", data, size + 8 + 16)[0]
        nacp_size = struct.unpack_from("<Q", data, size + 16 + 16)[0]
        start = size + nacp_off
        end = start + nacp_size
        if 0 <= start < end <= len(data):
            nacp = data[start:end]
    return size, segments, nacp


def _find_nro_dynamic(data):
    """Locate the dynamic section in a stripped NRO.

    The section headers are gone, but ``.dynamic`` is loaded in the data
    segment.  Anchor on the very rare ``DT_FLAGS_1`` tag (0x6ffffffb) and
    verify that ``DT_RELR`` / ``DT_RELRSZ`` follow it, then return
    (flags_1, relr, relrsz) or None.
    """
    if len(data) < 24:
        return None
    for i in range(0, len(data) - 8, 8):
        if struct.unpack_from("<Q", data, i)[0] != DT_FLAGS_1:
            continue
        flags_1 = struct.unpack_from("<Q", data, i + 8)[0]
        relr = relrsz = None
        for d in range(16, 0x80, 16):
            off = i + d
            if off + 16 > len(data):
                break
            tag = struct.unpack_from("<Q", data, off)[0]
            val = struct.unpack_from("<Q", data, off + 8)[0]
            if tag == DT_RELR:
                relr = val
            elif tag == DT_RELRSZ:
                relrsz = val
            elif tag == 0:
                break
        if relr is not None and relrsz is not None:
            return flags_1, relr, relrsz
    return None


def _nacp_field(nacp, off, length):
    if off + length > len(nacp):
        return ""
    raw = nacp[off:off + length]
    raw = raw.split(b"\x00", 1)[0]
    return raw.decode("utf-8", "replace").strip()


def _nacp_format_ok(value, maxlen):
    """Validate presence + printable-ASCII format of a NACP field."""
    if value == "":
        return False, "empty field"
    if len(value) > maxlen:
        return False, "field is %d bytes (max %d)" % (len(value), maxlen)
    if not all(0x20 <= ord(c) <= 0x7E for c in value):
        return False, "not printable ASCII"
    return True, ""


def _find_cpu_names(data):
    names = set()
    for m in re.finditer(rb"cortex-[a-z0-9]+", data):
        names.add(m.group(0).decode("ascii", "replace"))
    return sorted(names)


# --- Checks ------------------------------------------------------------------

def check_elf(path):
    findings = []

    try:
        data, header, sections, symbols, undef, dynamic, sec_name = _read_elf(path)
    except ValueError as exc:
        return [_fail("elf", str(exc))]

    # 1. AArch64 ELF (container sanity).
    machine = header["machine"]
    if machine == EM_AARCH64:
        findings.append(_pass("elf machine", "AArch64 (%d)" % machine))
    else:
        findings.append(_fail("elf machine", "machine=%d, expected AArch64 (%d)" % (machine, EM_AARCH64)))

    # 2. ET_DYN (PIE).
    e_type = header["type"]
    if e_type == ET_DYN:
        findings.append(_pass("elf type", "ET_DYN (%d) - PIE" % e_type))
    else:
        findings.append(_fail("elf type", "e_type=%d, expected ET_DYN (%d)" % (e_type, ET_DYN)))

    # 3. RELR relocations (.relr.dyn / DT_RELR).
    relr = dynamic.get(DT_RELR)
    relrsz = dynamic.get(DT_RELRSZ)
    has_relr_section = any(sec_name(s) == ".relr.dyn" for s in sections)
    if (relr and relrsz) or has_relr_section:
        findings.append(_pass(
            "relr",
            "DT_RELR=0x%x DT_RELRSZ=%d bytes%s"
            % (relr or 0, relrsz or 0, ", section .relr.dyn" if has_relr_section else ""),
        ))
    else:
        findings.append(_fail(
            "relr",
            "no DT_RELR/DT_RELRSZ in .dynamic and no .relr.dyn section found",
        ))

    # 4. CPU cortex-a78c (readable in the ELF's attributes/DWARF).
    cpu_names = _find_cpu_names(data)
    if "cortex-a78c" in cpu_names:
        findings.append(_pass("cpu", "found cortex-a78c (cortex names: %s)" % ", ".join(cpu_names)))
    elif cpu_names:
        findings.append(_fail(
            "cpu",
            "expected cortex-a78c, found %s (Switch 1 CPU flags)" % ", ".join(cpu_names),
        ))
    else:
        findings.append(_fail("cpu", "no cortex-* CPU attribute found (expected cortex-a78c)"))

    # 5. libounce.
    ounce_symbols = [n for n in symbols if "ounce" in n.lower()]
    if ounce_symbols:
        marker = next((n for n in ounce_symbols if n == "__ounce_platform"), ounce_symbols[0])
        findings.append(_pass("libounce", "symbol %r present (%d ounce* symbols)" % (marker, len(ounce_symbols))))
    else:
        libounce_strings = [s for s in (b"libounce", b"ouncevk", b"OUN0") if s in data]
        if libounce_strings:
            findings.append(_pass("libounce", "string(s) %s present (no ounce* symbols)" % [s.decode() for s in libounce_strings]))
        else:
            findings.append(_fail("libounce", "no libounce marker (no ounce* symbol, no 'libounce'/'ouncevk'/'OUN0' string) - built with libnx/switch_rules?"))

    # 6. kaihen (-lkaihen).  A binary that does not reference the kaiHEN JIT
    # does not need -lkaihen: missing kaihen symbols are then a SKIP, not a
    # FAIL.  FAIL only when the binary references JIT symbols but none are
    # defined (it uses the JIT without linking kaihen).
    kaihen_defined = [n for n in symbols if KAIHEN_SYMBOL_RE.search(n)]
    if kaihen_defined:
        findings.append(_pass("kaihen", "symbol %r present" % kaihen_defined[0]))
    else:
        jit_refs = sorted({n for n in undef if KAIHEN_SYMBOL_RE.search(n)})
        if jit_refs:
            findings.append(_fail(
                "kaihen",
                "references kaiHEN JIT symbol(s) %s but none defined (expected -lkaihen)"
                % ", ".join(jit_refs),
            ))
        else:
            findings.append(_skip(
                "kaihen",
                "no kaihen symbols and no kaiHEN JIT references - does not use the JIT, -lkaihen not required",
            ))

    # 7. NACP is not embedded in an ELF.
    findings.append(_skip("nacp", "NACP lives in the NRO (--nacp=); check the built .nro"))

    # 8. VideoCore ABI / MRT remap consistency (T462 / #671).
    all_elf_syms = set(symbols) | set(undef)
    elf_sentinels = sorted({s for s in all_elf_syms if ABI_SENTINEL_RE.search(s)})
    if len(elf_sentinels) > 1:
        findings.append(_fail("abi-sentinels", "multiple distinct ABI sentinel symbols in ELF: %s" % ", ".join(elf_sentinels)))
    elif len(elf_sentinels) == 1:
        findings.append(_pass("abi-sentinels", "uniform ABI sentinel %r" % elf_sentinels[0]))

    if any(MRT_REMAP_TRIGGER_RE.search(s) for s in all_elf_syms):
        try:
            defined_map, _undef_set, raw_secs, raw_etype = _read_elf_symbols_and_code(data)
            rt_sym = next((v for k, v in defined_map.items() if EXPORT_RT_SYM_RE.search(k)), None)
            if rt_sym is None:
                findings.append(_fail("mrt-remap-export", "BuildMrtRemap present in ELF but ExportRenderTarget symbol missing"))
            else:
                words = _extract_symbol_words(data, raw_secs, raw_etype, rt_sym)
                ok, detail = _check_export_render_target_mrt_remap(words)
                findings.append(_pass("mrt-remap-export", detail) if ok else _fail("mrt-remap-export", detail))
        except ValueError as exc:
            findings.append(_fail("mrt-remap-export", str(exc)))

    return findings


BUILD_ID_HEADER_MARKER = b"LIFT_BUILD_ID_FROM_NRO_HEADER_V1\x00"


def _check_build_id(data, reported, expected=None):
    """Compare session identity with the artifact; old builds stored it near the run path."""
    if expected and not re.fullmatch(r"[0-9a-fA-F]{32}", expected):
        return _fail("build id", "expected ID must be 32 hexadecimal digits")
    expected = expected.lower() if expected else None
    if not reported or not any(reported):
        return _fail("build id", "artifact has no GNU build ID") if expected or BUILD_ID_HEADER_MARKER in data else _skip("build id", "artifact has no build ID")
    actual = reported[:16].hex()
    if expected and actual != expected:
        return _fail("build id", "artifact=%s expected=%s" % (actual, expected))
    if BUILD_ID_HEADER_MARKER in data:
        return _pass("build id", "session reads final artifact ID=%s" % actual)
    marker = b"sdmc:/me1/runs\x00"
    found = set()
    for m in re.finditer(re.escape(marker), data):
        window = data[max(0, m.start()-256):m.start()]
        found.update(x.decode() for x in re.findall(rb"(?<![0-9a-f])[0-9a-f]{32}(?=\x00)", window))
    if len(found) == 1:
        embedded = found.pop()
        if embedded != actual:
            return _fail("build id", "session=%s artifact=%s" % (embedded, actual))
        return _pass("build id", "session and artifact=%s" % actual)
    if expected or found:
        return _fail("build id", "cannot identify unique session identity")
    return _skip("build id", "no session identity marker")


def _elf_build_id(data, sections, sec_name):
    for section in sections:
        if sec_name(section) != ".note.gnu.build-id":
            continue
        off, size = section["offset"], section["size"]
        note = data[off:off+size]
        if len(note) >= 16:
            namesz, descsz, kind = struct.unpack_from("<III", note)
            start = 12 + ((namesz+3) & ~3)
            if kind == 3 and note[12:12+namesz] == b"GNU\x00" and descsz >= 16 and start+descsz <= len(note):
                return note[start:start+descsz]
    return None


def check_nro(path, title=None, author=None, version=None, expected_build_id=None):
    findings = []
    with open(path, "rb") as f:
        data = f.read()

    # 1. NRO container.
    if len(data) < 0x80 or data[0x10:0x14] != NRO_MAGIC:
        return [_fail("nro", "missing NRO0 magic at 0x10 (found %r)" % data[0x10:0x14])]
    preamble = data[0x08:0x10]
    if preamble == NRO_PREAMBLE:
        findings.append(_pass("nro", "NRO0 magic + HOMEBREW preamble present (%d bytes)" % len(data)))
    else:
        findings.append(_fail("nro", "NRO0 magic present but preamble at 0x08 is %r, expected %r" % (preamble, NRO_PREAMBLE)))

    try:
        size, segments, nacp = _read_nro(data)
    except ValueError as exc:
        return findings + [_fail("nro", str(exc))]

    findings.append(_check_build_id(data[:size], data[0x40:0x60], expected_build_id))
    findings.append(_check_nro_sysregs(data, size, segments[0]))

    # 2. ET_DYN / PIE (read from DF_1_PIE in .dynamic).
    dyn = _find_nro_dynamic(data)
    if dyn is None:
        findings.append(_fail("elf type", "no .dynamic/DT_FLAGS_1 found - cannot read DF_1_PIE"))
        findings.append(_fail("relr", "no .dynamic/DT_FLAGS_1 found - cannot read DT_RELR"))
    else:
        flags_1, relr, relrsz = dyn
        if flags_1 & DF_1_PIE:
            findings.append(_pass("elf type", "DF_1_PIE set (flags_1=0x%x) - PIE" % flags_1))
        else:
            findings.append(_fail("elf type", "DF_1_PIE not set (flags_1=0x%x, expected bit 0x%x)" % (flags_1, DF_1_PIE)))
        if relr and relrsz:
            findings.append(_pass("relr", "DT_RELR=0x%x DT_RELRSZ=%d bytes" % (relr, relrsz)))
        else:
            findings.append(_fail("relr", "DT_RELR/DT_RELRSZ missing or zero (relr=0x%x relrsz=%d)" % (relr or 0, relrsz or 0)))

    # 3. CPU: stripped from the NRO.
    findings.append(_skip("cpu", "CPU attributes are not readable in a stripped NRO; check the matching .elf"))

    # 4. libounce (OUN0 OunceInfo block, platform 2).
    ounce_at = data.find(OUNCE_MAGIC)
    if ounce_at < 0:
        findings.append(_fail("libounce", "no 'OUN0' OunceInfo block found - not a libounce build (built with libnx/switch_rules?)"))
    else:
        platform = struct.unpack_from("<I", data, ounce_at + 4)[0] if ounce_at + 8 <= len(data) else None
        if platform == SWITCH2_PLATFORM:
            findings.append(_pass("libounce", "OUN0 present, platform=%d (Switch 2)" % platform))
        else:
            findings.append(_fail("libounce", "OUN0 present but platform=%r, expected %d" % (platform, SWITCH2_PLATFORM)))

    # 5. kaihen (-lkaihen): kaiHEN JIT SVC fingerprint or kaihen strings.
    kaihen_markers = []
    if KAIHEN_JIT_SVC in data:
        kaihen_markers.append("kaiHEN JIT SVC (mov w0,#0xfdf2)")
    for s in (b"kaihen", b"kaiHEN"):
        if s in data:
            kaihen_markers.append("string %r" % s.decode())
            break
    if kaihen_markers:
        findings.append(_pass("kaihen", "found %s" % " + ".join(kaihen_markers)))
    else:
        findings.append(_skip("kaihen", "no kaihen marker in stripped NRO (kaihen is code-only); verify -lkaihen in the matching .elf"))

    # 6. NACP metadata: exact match when --title/--author/--version are given,
    #    otherwise presence + printable-ASCII format only (no fixed string).
    if not nacp:
        findings.append(_fail("nacp", "no NACP found in NRO asset section (missing ASET/nacp entry)"))
    else:
        found_title = _nacp_field(nacp, 0x000, 0x200)
        found_author = _nacp_field(nacp, 0x200, 0x100)
        found_version = _nacp_field(nacp, 0x3060, 0x10)
        for field, found, expected, maxlen in (
            ("nacp title", found_title, title, 0x200),
            ("nacp author", found_author, author, 0x100),
            ("nacp version", found_version, version, 0x10),
        ):
            if expected is not None:
                if found == expected:
                    findings.append(_pass(field, "%r" % found))
                else:
                    findings.append(_fail(field, "expected %r, found %r" % (expected, found)))
            else:
                ok, why = _nacp_format_ok(found, maxlen)
                if ok:
                    findings.append(_pass(field, "%r" % found))
                else:
                    findings.append(_fail(field, "%s (found %r)" % (why, found)))

    return findings


# --- VideoCore ABI / ODR & MRT remap guards (T462 / #671) --------------------

AR_MAGIC = b"!<arch>\n"
ABI_SENTINEL_RE = re.compile(
    r"(?:me1_)?(?:videocore|shader|runtime_info)_abi_sentinel\w*"
    r"|RuntimeInfoAbiSentinel\w*|kRuntimeInfoAbi\w*",
    re.IGNORECASE,
)
MRT_REMAP_TRIGGER_RE = re.compile(r"BuildMrtRemap|mrt_remap")
EXPORT_RT_SYM_RE = re.compile(r"ExportRenderTarget")

ABI_CRITICAL_TUS = (
    ("vk_pipeline_cache", "vk_pipeline_cache.cpp.o"),
    ("export", "export.cpp.o"),
    ("spirv_emit_context", "spirv_emit_context.cpp.o"),
    ("vk_graphics_pipeline", "vk_graphics_pipeline.cpp.o"),
)
ABI_MTIME_PREFIXES = (
    "src__shader_recompiler__",
    "src__video_core__renderer_vulkan__",
)


def _parse_ar_members(data):
    """Parse a GNU ar archive into a list of (name, mtime_int, payload_bytes)."""
    if not data.startswith(AR_MAGIC):
        raise ValueError("not a GNU ar archive (missing !<arch>\\n magic)")
    pos = len(AR_MAGIC)
    long_names = b""
    members = []
    n = len(data)
    while pos + 60 <= n:
        hdr = data[pos:pos + 60]
        if hdr[58:60] != b"`\n":
            raise ValueError("corrupt ar member header at offset 0x%x" % pos)
        raw_name = hdr[0:16].decode("latin-1")
        mtime_str = hdr[16:28].decode("latin-1").strip()
        size_str = hdr[48:58].decode("latin-1").strip()
        mtime = int(mtime_str) if mtime_str else 0
        size = int(size_str)
        payload_start = pos + 60
        payload_end = payload_start + size
        if payload_end > n:
            raise ValueError("truncated ar member payload at offset 0x%x" % pos)
        payload = data[payload_start:payload_end]
        pos = payload_end + (size & 1)

        if raw_name.startswith("//"):
            long_names = payload
            continue
        if raw_name.startswith("/ ") or raw_name.startswith("/SYM64/"):
            continue
        if raw_name.startswith("/"):
            off = int(raw_name[1:].strip())
            end = long_names.find(b"/\n", off)
            if end == -1:
                end = long_names.find(b"\n", off)
            name = long_names[off:end].decode("utf-8", errors="replace") if end != -1 else raw_name.strip()
        else:
            name = raw_name.strip().rstrip("/")
        members.append((name, mtime, payload))
    return members


def _read_elf_symbols_and_code(data):
    """Parse ELF64 LE symbol table and section table from raw bytes.

    Returns (defined_map, undef_set, sections) where defined_map maps
    symbol name -> (shndx, st_value, st_size).
    """
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("not a 64-bit little-endian ELF object")
    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_shentsize, e_shnum = struct.unpack_from("<HH", data, 58)
    sections = []
    if e_shoff and e_shnum and e_shentsize >= 64:
        for i in range(e_shnum):
            off = e_shoff + i * e_shentsize
            if off + 64 > len(data):
                break
            fields = struct.unpack_from("<IIQQQQIIQQ", data, off)
            sections.append({
                "type": fields[1],
                "flags": fields[2],
                "addr": fields[3],
                "offset": fields[4],
                "size": fields[5],
                "link": fields[6],
                "entsize": fields[9],
            })
    defined = {}
    undef = set()
    for s in sections:
        if s["type"] not in (SHT_SYMTAB, SHT_DYNSYM):
            continue
        entsize = s["entsize"] or 24
        strtab_idx = s["link"]
        if strtab_idx >= len(sections):
            continue
        strtab = sections[strtab_idx]
        s_off, s_sz = strtab["offset"], strtab["size"]
        for off in range(s["offset"], s["offset"] + s["size"], entsize):
            if off + 24 > len(data):
                break
            st_name, _st_info, _st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, off)
            if st_name == 0 or st_name >= s_sz:
                continue
            end = data.find(b"\x00", s_off + st_name, s_off + s_sz)
            if end == -1:
                continue
            name = data[s_off + st_name:end].decode("utf-8", errors="replace")
            if st_shndx == 0:
                undef.add(name)
            else:
                defined[name] = (st_shndx, st_value, st_size)
    return defined, undef, sections, e_type


def _extract_symbol_words(data, sections, e_type, sym_tuple):
    """Return tuple of AArch64 32-bit instruction words for a defined symbol."""
    shndx, st_value, st_size = sym_tuple
    if shndx == 0 or shndx >= len(sections) or st_size < 4:
        return ()
    sec = sections[shndx]
    if e_type == 1:  # ET_REL: st_value is offset inside section
        file_off = sec["offset"] + st_value
    else:            # ET_DYN / ET_EXEC: st_value is virtual address
        file_off = sec["offset"] + (st_value - sec["addr"])
    if file_off < 0 or file_off + st_size > len(data):
        return ()
    count = st_size // 4
    return struct.unpack_from("<%dI" % count, data, file_off)


def _check_export_render_target_mrt_remap(words):
    """Verify AArch64 machine code of ExportRenderTarget applies mrt_remap[8].

    Legacy layout (without mrt_remap):
      - reads dual_source_blending at offset 241 (0xF1): ldrb wN, [xM, #241]
      - indexes color_buffers directly at offset 0xAC: add xN, xM, #0xac
      - no indexed byte load from mrt_remap and no cb >= 8 bounds guard.
    Remapped layout (with mrt_remap[8] at 0xAC):
      - indexed byte load (ldrb wN, [xM, xK, ...]) or dual_source_blending at #249 / color_buffers at #0xB4
      - bounds check cb >= 8 (cmp w/x, #7 or #8, or tst/tbnz/tbz on upper bits).
    """
    if not words:
        return False, "ExportRenderTarget has empty code"
    has_legacy_dsb_241 = False
    has_new_dsb_249 = False
    has_new_cb_b4 = False
    has_indexed_ldrb = False
    has_cb_bounds_8 = False
    for w in words:
        # ldrb wT, [xN, #241] (unsigned imm12=241 -> 0x3943c400, mask 0xfffffc00)
        if (w & 0xfffffc00) == 0x3943c400:
            has_legacy_dsb_241 = True
        # ldrb wT, [xN, #249] (unsigned imm12=249 -> 0x3943e400, mask 0xfffffc00)
        if (w & 0xfffffc00) == 0x3943e400:
            has_new_dsb_249 = True
        # add xD, xN, #0xb4 (imm12=0xb4 -> 0x9102d000, mask 0xfffffc00)
        if (w & 0xfffffc00) == 0x9102d000:
            has_new_cb_b4 = True
        # ldrb wT, [xN, xM/wM, ...] (register offset: bits 31..21 = 00111000011, bit 11..10 = 10)
        if (w & 0xffe00c00) == 0x38600800:
            has_indexed_ldrb = True
        # cmp wN/xN, #7 (imm12=7) or #8 (imm12=8): subs wzr/xzr, Rn, #imm
        if (w & 0x7ffffc1f) in (0x71001c1f, 0x7100201f):
            has_cb_bounds_8 = True
        # tst wN, #0xfffffff8 (immr=0x1d, imms=0x1c -> 0x721d701f) or tbnz/tbz bit >= 3
        if (w & 0x7ffffc1f) == 0x721d701f:
            has_cb_bounds_8 = True

    if has_legacy_dsb_241 and not (has_indexed_ldrb and has_cb_bounds_8):
        return False, "ExportRenderTarget uses legacy RuntimeInfo layout (ldrb #241, no mrt_remap/cb>=8 guard)"
    if (has_indexed_ldrb or has_new_cb_b4 or has_new_dsb_249) and has_cb_bounds_8:
        return True, "ExportRenderTarget applies mrt_remap (indexed_ldrb=%s cb_b4=%s dsb_249=%s bounds_8=%s)" % (
            has_indexed_ldrb, has_new_cb_b4, has_new_dsb_249, has_cb_bounds_8
        )
    return False, "ExportRenderTarget missing mrt_remap lookup or cb>=8 guard (indexed_ldrb=%s cb_b4=%s bounds_8=%s)" % (
        has_indexed_ldrb, has_new_cb_b4, has_cb_bounds_8
    )


def check_videocore_archive(path, require_mrt_remap=False):
    """Check a libshadps4_videocore_sw2.a archive for ABI/ODR consistency."""
    findings = []
    try:
        with open(path, "rb") as f:
            data = f.read()
        members = _parse_ar_members(data)
    except (OSError, ValueError) as exc:
        return [_fail("ar", str(exc))]

    has_mrt_remap = bool(require_mrt_remap)
    tu_sentinels = {}
    tu_mtimes = {}
    export_rt_code = None
    export_tu_found = False

    scoped_zero = []
    scoped_nonzero = []

    for name, mtime, payload in members:
        if any(name.startswith(pref) for pref in ABI_MTIME_PREFIXES):
            if mtime == 0:
                scoped_zero.append(name)
            else:
                scoped_nonzero.append(name)

        if not payload.startswith(b"\x7fELF"):
            continue
        try:
            defined, undef, sections, e_type = _read_elf_symbols_and_code(payload)
        except ValueError:
            continue

        all_syms = set(defined.keys()) | undef
        if not has_mrt_remap and any(MRT_REMAP_TRIGGER_RE.search(s) for s in all_syms):
            has_mrt_remap = True

        for tu_key, suffix in ABI_CRITICAL_TUS:
            if name.endswith(suffix):
                sentinels = sorted({s for s in all_syms if ABI_SENTINEL_RE.search(s)})
                tu_sentinels[tu_key] = sentinels
                tu_mtimes[tu_key] = mtime
                if tu_key == "export":
                    export_tu_found = True
                    for sym_name, sym_info in defined.items():
                        if EXPORT_RT_SYM_RE.search(sym_name):
                            export_rt_code = _extract_symbol_words(payload, sections, e_type, sym_info)
                            break

    # 1. Mixed 1970 (mtime==0) vs rebuilt objects in shader_recompiler / renderer_vulkan when mrt_remap present.
    if has_mrt_remap:
        if scoped_zero and scoped_nonzero:
            sample = ", ".join(scoped_zero[:4])
            findings.append(_fail(
                "ar-abi-mtime",
                "mixed 1970 (mtime=0) objects (%d) with rebuilt objects (%d) under shader_recompiler/renderer_vulkan with mrt_remap (e.g. %s)"
                % (len(scoped_zero), len(scoped_nonzero), sample),
            ))
        else:
            findings.append(_pass(
                "ar-abi-mtime",
                "no 1970/rebuilt mtime mix under shader_recompiler/renderer_vulkan (zero=%d nonzero=%d)"
                % (len(scoped_zero), len(scoped_nonzero)),
            ))
    else:
        findings.append(_pass(
            "ar-abi-mtime",
            "mrt_remap not active; archive mtime mix check passed (zero=%d nonzero=%d)"
            % (len(scoped_zero), len(scoped_nonzero)),
        ))

    # 2. Identical ABI sentinel symbols across vk_pipeline_cache, export, spirv_emit_context, vk_graphics_pipeline.
    present_tus = sorted(tu_sentinels.keys())
    any_sentinel = any(tu_sentinels[k] for k in present_tus)
    if any_sentinel:
        ref_key = present_tus[0]
        ref_val = tu_sentinels[ref_key]
        mismatches = [
            "%s=%s" % (k, tu_sentinels[k])
            for k in present_tus
            if tu_sentinels[k] != ref_val
        ]
        if mismatches:
            findings.append(_fail(
                "abi-sentinels",
                "ABI sentinel mismatch across critical TUs (ref %s=%s; diffs: %s)"
                % (ref_key, ref_val, "; ".join(mismatches)),
            ))
        else:
            findings.append(_pass(
                "abi-sentinels",
                "identical ABI sentinels %s across %s" % (ref_val, ", ".join(present_tus)),
            ))
    elif has_mrt_remap:
        stale_tus = [k for k in present_tus if tu_mtimes.get(k, 0) == 0]
        if stale_tus:
            findings.append(_fail(
                "abi-sentinels",
                "mrt_remap active without uniform ABI sentinels and 1970 critical TU(s): %s"
                % ", ".join(stale_tus),
            ))
        else:
            findings.append(_pass(
                "abi-sentinels",
                "no conflicting ABI sentinels across %s" % (", ".join(present_tus) or "none"),
            ))
    else:
        findings.append(_pass("abi-sentinels", "no ABI sentinel mismatch"))

    # 3. Real MRT remap presence in ExportRenderTarget when mrt_remap is active.
    if has_mrt_remap:
        if not export_tu_found:
            findings.append(_fail("mrt-remap-export", "mrt_remap active but export.cpp.o not found in archive"))
        elif export_rt_code is None:
            findings.append(_fail("mrt-remap-export", "mrt_remap active but ExportRenderTarget symbol not found in export.cpp.o"))
        else:
            ok, detail = _check_export_render_target_mrt_remap(export_rt_code)
            findings.append(_pass("mrt-remap-export", detail) if ok else _fail("mrt-remap-export", detail))
    else:
        findings.append(_skip("mrt-remap-export", "mrt_remap not active in archive"))

    return findings


# --- Source-to-commit provenance gate (T1637) --------------------------------

def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _parse_source_map_spec(spec):
    if "=" not in spec:
        raise ValueError("invalid --source-map %r (expected GIT_PATH=LOCAL_PATH)" % (spec,))
    git_path, local_path = spec.split("=", 1)
    git_path = git_path.strip().replace("\\", "/")
    local_path = local_path.strip()
    if not git_path or not local_path:
        raise ValueError("invalid --source-map %r (empty git or local path)" % (spec,))
    return git_path, local_path


def _load_source_manifest(manifest_path):
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("%s: manifest root must be a JSON object" % manifest_path)
    repo = data.get("repo")
    commit = data.get("commit")
    files = data.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("%s: manifest must contain non-empty 'files' object" % manifest_path)
    pairs = []
    for gp, lp in files.items():
        if not isinstance(gp, str) or not isinstance(lp, str) or not gp.strip() or not lp.strip():
            raise ValueError("%s: invalid file mapping %r -> %r" % (manifest_path, gp, lp))
        pairs.append((gp.strip().replace("\\", "/"), lp.strip()))
    return repo, commit, pairs


def check_source_provenance(repo, commit, source_maps):
    """Verify exact byte-for-byte SHA256 match between compiled local sources and Git commit blobs."""
    findings = []
    if not commit:
        return [_fail("source-commit", "missing --source-commit for source provenance check")]
    if not source_maps:
        return [_fail("source-map", "at least one GIT_PATH=LOCAL_PATH mapping is required")]

    rev_proc = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--verify", "%s^{commit}" % commit],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if rev_proc.returncode != 0:
        err = (rev_proc.stderr or rev_proc.stdout).strip()
        return [_fail("source-commit", "cannot resolve commit %r in %s: %s" % (commit, repo, err))]
    resolved = rev_proc.stdout.strip()
    findings.append(_pass("source-commit", "resolved %s -> %s in %s" % (commit, resolved, repo)))

    for git_path, local_path in source_maps:
        if not os.path.isfile(local_path):
            findings.append(_fail("source-provenance", "%s: local compiled source missing (%s)" % (git_path, local_path)))
            continue
        local_sha = _sha256_file(local_path)

        oid_proc = subprocess.run(
            ["git", "-C", repo, "rev-parse", "--verify", "%s:%s" % (resolved, git_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if oid_proc.returncode != 0:
            err = (oid_proc.stderr or oid_proc.stdout).strip()
            findings.append(_fail(
                "source-provenance",
                "%s: missing in commit %s (%s)" % (git_path, resolved[:12], err),
            ))
            continue
        git_oid = oid_proc.stdout.strip()

        blob_proc = subprocess.run(
            ["git", "-C", repo, "show", "%s:%s" % (resolved, git_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if blob_proc.returncode != 0:
            err = blob_proc.stderr.decode("utf-8", errors="replace").strip()
            findings.append(_fail(
                "source-provenance",
                "%s: failed reading blob from %s (%s)" % (git_path, resolved[:12], err),
            ))
            continue
        blob_sha = _sha256_bytes(blob_proc.stdout)

        if blob_sha != local_sha:
            findings.append(_fail(
                "source-provenance",
                "%s != %s (commit_blob_sha256=%s != local_sha256=%s, git_blob=%s, commit=%s)"
                % (git_path, local_path, blob_sha, local_sha, git_oid[:12], resolved[:12]),
            ))
        else:
            findings.append(_pass(
                "source-provenance",
                "%s == %s (sha256=%s, git_blob=%s, commit=%s)"
                % (git_path, local_path, local_sha, git_oid[:12], resolved[:12]),
            ))
    return findings


# --- Hardened source->object provenance gate (T1658) -------------------------

SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
RECEIPT_SCHEMA_VERSION = "2.0"
REQUIRED_PRODUCER_KIND = "compile_wrapper"


def _is_sha256_hex(val):
    return isinstance(val, str) and bool(SHA256_HEX_RE.match(val))


def compute_receipt_digest(receipt):
    """Canonical SHA256 over receipt fields excluding receipt_digest_sha256."""
    body = {k: v for k, v in receipt.items() if k != "receipt_digest_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return _sha256_bytes(canonical)


def _git_resolve_and_blob(repo, commit, git_path, cache):
    """Resolve commit and fetch exact Git blob OID and SHA256 (cached)."""
    c_key = ("commit", repo, commit)
    if c_key not in cache:
        rev_proc = subprocess.run(
            ["git", "-C", repo, "rev-parse", "--verify", "%s^{commit}" % commit],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if rev_proc.returncode != 0:
            cache[c_key] = (None, (rev_proc.stderr or rev_proc.stdout).strip())
        else:
            cache[c_key] = (rev_proc.stdout.strip(), None)
    resolved, err = cache[c_key]
    if err is not None:
        return None, None, None, "cannot resolve commit %r in %s: %s" % (commit, repo, err)

    b_key = ("blob", repo, resolved, git_path)
    if b_key not in cache:
        oid_proc = subprocess.run(
            ["git", "-C", repo, "rev-parse", "--verify", "%s:%s" % (resolved, git_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if oid_proc.returncode != 0:
            cache[b_key] = (None, None, "missing blob %s in %s (%s)" % (git_path, resolved[:12], (oid_proc.stderr or oid_proc.stdout).strip()))
        else:
            blob_proc = subprocess.run(
                ["git", "-C", repo, "show", "%s:%s" % (resolved, git_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if blob_proc.returncode != 0:
                cache[b_key] = (None, None, "failed reading blob %s in %s" % (git_path, resolved[:12]))
            else:
                cache[b_key] = (oid_proc.stdout.strip(), _sha256_bytes(blob_proc.stdout), None)
    git_oid, blob_sha, b_err = cache[b_key]
    if b_err is not None:
        return resolved, None, None, b_err
    return resolved, git_oid, blob_sha, None


def _norm_path(path):
    return os.path.normcase(os.path.abspath(path))


def _verify_file_entry(entry, role, default_repo, git_cache, require_disk=True):
    """Validate one source/header/script/input entry from a compile receipt.

    Returns (blob_ok, errors).
    """
    errors = []
    if not isinstance(entry, dict):
        return False, ["%s: entry must be an object" % role]

    origin = entry.get("origin")
    lp = entry.get("local_path")
    sha_before = entry.get("sha256_before")
    sha_after = entry.get("sha256_after")

    if not isinstance(lp, str) or not lp.strip():
        errors.append("%s: missing local_path" % role)
    if not _is_sha256_hex(sha_before):
        errors.append("%s (%s): missing or invalid sha256_before" % (role, lp or "?"))
    if not _is_sha256_hex(sha_after):
        errors.append("%s (%s): missing or invalid sha256_after" % (role, lp or "?"))
    if _is_sha256_hex(sha_before) and _is_sha256_hex(sha_after) and sha_before != sha_after:
        errors.append(
            "%s (%s): file mutated during compilation (before=%s != after=%s)"
            % (role, lp or "?", sha_before[:12], sha_after[:12])
        )

    if require_disk and isinstance(lp, str) and lp.strip():
        if not os.path.isfile(lp):
            errors.append("%s (%s): local file missing on disk" % (role, lp))
        elif _is_sha256_hex(sha_after):
            disk_sha = _sha256_file(lp)
            if disk_sha != sha_after:
                errors.append(
                    "%s (%s): altered on disk vs receipt (disk=%s != receipt=%s)"
                    % (role, lp, disk_sha[:12], sha_after[:12])
                )

    blob_ok = True
    if origin == "git":
        repo = entry.get("repo") or default_repo
        commit = entry.get("commit")
        gp = entry.get("git_path")
        rec_blob_sha = entry.get("git_blob_sha256")
        if not repo or not commit or not gp or not _is_sha256_hex(rec_blob_sha):
            blob_ok = False
            errors.append("%s (%s): incomplete git blob metadata (repo/commit/git_path/git_blob_sha256)" % (role, lp or gp or "?"))
        else:
            gp_norm = gp.strip().replace("\\", "/")
            _, _, live_blob_sha, g_err = _git_resolve_and_blob(repo, commit, gp_norm, git_cache)
            if g_err is not None:
                blob_ok = False
                errors.append("%s (%s): %s" % (role, gp_norm, g_err))
            else:
                if live_blob_sha != rec_blob_sha:
                    blob_ok = False
                    errors.append(
                        "%s (%s): receipt git_blob_sha256 (%s) != live Git blob (%s)"
                        % (role, gp_norm, rec_blob_sha[:12], live_blob_sha[:12])
                    )
                if _is_sha256_hex(sha_before) and live_blob_sha != sha_before:
                    blob_ok = False
                    errors.append(
                        "%s (%s): compiled source sha256_before (%s) != Git blob (%s)"
                        % (role, gp_norm, sha_before[:12], live_blob_sha[:12])
                    )
                if _is_sha256_hex(sha_after) and live_blob_sha != sha_after:
                    blob_ok = False
                    errors.append(
                        "%s (%s): compiled source sha256_after (%s) != Git blob (%s)"
                        % (role, gp_norm, sha_after[:12], live_blob_sha[:12])
                    )
    elif origin not in ("generated", "local"):
        blob_ok = False
        errors.append("%s (%s): invalid origin %r (expected 'git' or 'generated')" % (role, lp or "?", origin))

    return (blob_ok and not errors), errors


def verify_compile_receipt(
    receipt_path,
    *,
    expected_object_name=None,
    selected_object_sha256=None,
    selected_object_path=None,
    default_repo=None,
    require_disk_sources=True,
    git_cache=None,
):
    """Validate a compile-generated provenance receipt for a newly compiled object.

    Distinguishes source<->blob equality from source->object linkage.
    Returns (findings, object_report).
    """
    if git_cache is None:
        git_cache = {}
    findings = []
    errors = []
    blob_errors = []
    linkage_errors = []

    obj_label = expected_object_name or os.path.basename(receipt_path)
    if not os.path.isfile(receipt_path):
        msg = "%s: compile receipt missing (%s)" % (obj_label, receipt_path)
        findings.append(_fail("object-linkage", msg))
        return findings, {
            "object": obj_label,
            "kind": "new",
            "source_blob_equality": "FAIL",
            "source_object_linkage": "FAIL",
            "missing": [msg],
        }

    try:
        with open(receipt_path, "r", encoding="utf-8-sig") as f:
            receipt = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        msg = "%s: cannot parse compile receipt %s (%s)" % (obj_label, receipt_path, exc)
        findings.append(_fail("object-linkage", msg))
        return findings, {
            "object": obj_label,
            "kind": "new",
            "source_blob_equality": "FAIL",
            "source_object_linkage": "FAIL",
            "missing": [msg],
        }

    if not isinstance(receipt, dict):
        msg = "%s: compile receipt root must be a JSON object" % obj_label
        findings.append(_fail("object-linkage", msg))
        return findings, {
            "object": obj_label,
            "kind": "new",
            "source_blob_equality": "FAIL",
            "source_object_linkage": "FAIL",
            "missing": [msg],
        }

    # 1. Producer & receipt integrity (reject manual hash lists and hand edits).
    if receipt.get("schema_version") != RECEIPT_SCHEMA_VERSION:
        linkage_errors.append(
            "%s: unsupported or missing schema_version %r (expected %r)"
            % (obj_label, receipt.get("schema_version"), RECEIPT_SCHEMA_VERSION)
        )
    if receipt.get("producer_kind") != REQUIRED_PRODUCER_KIND:
        linkage_errors.append(
            "%s: receipt producer_kind=%r is not compile-generated (expected %r; manual hash lists are rejected)"
            % (obj_label, receipt.get("producer_kind"), REQUIRED_PRODUCER_KIND)
        )
    rec_digest = receipt.get("receipt_digest_sha256")
    if not _is_sha256_hex(rec_digest):
        linkage_errors.append("%s: missing or invalid receipt_digest_sha256" % obj_label)
    else:
        calc_digest = compute_receipt_digest(receipt)
        if calc_digest != rec_digest:
            linkage_errors.append(
                "%s: receipt_digest_sha256 mismatch (receipt tampered/manually edited: recorded=%s != computed=%s)"
                % (obj_label, rec_digest[:12], calc_digest[:12])
            )

    # 2. Execution timestamps, command and toolchain.
    started_utc = receipt.get("started_utc")
    finished_utc = receipt.get("finished_utc")
    if not isinstance(started_utc, str) or not isinstance(finished_utc, str) or not started_utc or not finished_utc:
        linkage_errors.append("%s: missing started_utc/finished_utc in compile receipt" % obj_label)
    elif finished_utc < started_utc:
        linkage_errors.append("%s: finished_utc (%s) precedes started_utc (%s)" % (obj_label, finished_utc, started_utc))

    if receipt.get("compile_returncode") != 0:
        linkage_errors.append("%s: compile_returncode=%r (must be 0)" % (obj_label, receipt.get("compile_returncode")))

    cmd = receipt.get("command")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) and x for x in cmd):
        linkage_errors.append("%s: missing or invalid compile command argv" % obj_label)
    else:
        if "-c" not in cmd or "-o" not in cmd:
            linkage_errors.append("%s: compile command must include '-c' and '-o'" % obj_label)

    tc = receipt.get("toolchain")
    if not isinstance(tc, dict):
        linkage_errors.append("%s: missing toolchain metadata" % obj_label)
    else:
        for req_k in ("compiler_path", "compiler_version"):
            if not isinstance(tc.get(req_k), str) or not tc.get(req_k).strip():
                linkage_errors.append("%s: missing toolchain.%s" % (obj_label, req_k))
        if not _is_sha256_hex(tc.get("compiler_sha256")):
            linkage_errors.append("%s: missing or invalid toolchain.compiler_sha256" % obj_label)

    # 3. Transformations / generators.
    transforms = receipt.get("transformations")
    transform_outputs = {}  # norm_path -> sha256_after
    if not isinstance(transforms, list):
        linkage_errors.append("%s: missing 'transformations' list (use [] if none)" % obj_label)
        transforms = []
    for idx, tr in enumerate(transforms):
        t_role = "%s:transform[%d]" % (obj_label, idx)
        if not isinstance(tr, dict):
            linkage_errors.append("%s must be an object" % t_role)
            continue
        if tr.get("returncode") != 0:
            linkage_errors.append("%s: returncode=%r (must be 0)" % (t_role, tr.get("returncode")))
        t_cmd = tr.get("command")
        if not isinstance(t_cmd, list) or not t_cmd:
            linkage_errors.append("%s: missing command" % t_role)
        s_ok, s_errs = _verify_file_entry(tr.get("script"), t_role + ".script", default_repo, git_cache, require_disk=require_disk_sources)
        if not s_ok:
            blob_errors.extend(s_errs)
            linkage_errors.extend(s_errs)
        t_inputs = tr.get("inputs")
        if not isinstance(t_inputs, list) or not t_inputs:
            linkage_errors.append("%s: missing non-empty inputs list" % t_role)
        else:
            for i_idx, inp in enumerate(t_inputs):
                i_ok, i_errs = _verify_file_entry(inp, "%s.input[%d]" % (t_role, i_idx), default_repo, git_cache, require_disk=require_disk_sources)
                if not i_ok:
                    blob_errors.extend(i_errs)
                    linkage_errors.extend(i_errs)
        t_outputs = tr.get("outputs")
        if not isinstance(t_outputs, list) or not t_outputs:
            linkage_errors.append("%s: missing non-empty outputs list" % t_role)
        else:
            for o_idx, out_rec in enumerate(t_outputs):
                if not isinstance(out_rec, dict) or not out_rec.get("local_path") or not _is_sha256_hex(out_rec.get("sha256_after")):
                    linkage_errors.append("%s.output[%d]: missing local_path or sha256_after" % (t_role, o_idx))
                else:
                    transform_outputs[_norm_path(out_rec["local_path"])] = out_rec["sha256_after"]

    # 4. Sources and headers (and depfile closure).
    sources = receipt.get("sources")
    if not isinstance(sources, list) or not sources:
        blob_errors.append("%s: missing non-empty sources list" % obj_label)
        linkage_errors.append("%s: missing non-empty sources list" % obj_label)
        sources = []

    repo_roots = set()
    for s_idx, src in enumerate(sources):
        s_role = "%s:source[%d]" % (obj_label, s_idx)
        s_ok, s_errs = _verify_file_entry(src, s_role, default_repo, git_cache, require_disk=require_disk_sources)
        if not s_ok:
            blob_errors.extend(s_errs)
            linkage_errors.extend(s_errs)
        if isinstance(src, dict):
            if src.get("repo"):
                repo_roots.add(_norm_path(src["repo"]))
            origin = src.get("origin")
            requires_tr = bool(src.get("requires_transformation")) or (origin == "generated")
            if requires_tr:
                lp = src.get("local_path")
                expected_tr_sha = transform_outputs.get(_norm_path(lp)) if isinstance(lp, str) and lp else None
                if expected_tr_sha is None:
                    linkage_errors.append(
                        "%s: omitted transformation for generated source %s" % (s_role, lp or "?")
                    )
                elif _is_sha256_hex(src.get("sha256_before")) and expected_tr_sha != src.get("sha256_before"):
                    linkage_errors.append(
                        "%s: generated source sha256_before (%s) != transformation output sha256 (%s)"
                        % (s_role, src.get("sha256_before")[:12], expected_tr_sha[:12])
                    )

    headers = receipt.get("headers")
    if not isinstance(headers, list):
        linkage_errors.append("%s: missing 'headers' list (use [] if none)" % obj_label)
        headers = []
    recorded_header_paths = set()
    for h_idx, hdr in enumerate(headers):
        h_role = "%s:header[%d]" % (obj_label, h_idx)
        h_ok, h_errs = _verify_file_entry(hdr, h_role, default_repo, git_cache, require_disk=require_disk_sources)
        if not h_ok:
            blob_errors.extend(h_errs)
            linkage_errors.extend(h_errs)
        if isinstance(hdr, dict) and isinstance(hdr.get("local_path"), str) and hdr["local_path"].strip():
            recorded_header_paths.add(_norm_path(hdr["local_path"]))
            if hdr.get("repo"):
                repo_roots.add(_norm_path(hdr["repo"]))

    if default_repo:
        repo_roots.add(_norm_path(default_repo))

    depfile = receipt.get("depfile")
    if isinstance(depfile, dict):
        dep_path = depfile.get("path")
        dep_sha = depfile.get("sha256")
        if require_disk_sources and isinstance(dep_path, str) and os.path.isfile(dep_path) and _is_sha256_hex(dep_sha):
            if _sha256_file(dep_path) != dep_sha:
                linkage_errors.append("%s: depfile %s altered on disk vs receipt" % (obj_label, dep_path))
        for raw_h in depfile.get("headers_discovered") or []:
            nh = _norm_path(raw_h)
            in_repo = any(nh.startswith(r + os.sep) for r in repo_roots)
            if in_repo and nh not in recorded_header_paths:
                linkage_errors.append("%s: depfile header omitted from receipt headers: %s" % (obj_label, raw_h))

    # 5. Output object binding & link selection check.
    obj_rec = receipt.get("object")
    if not isinstance(obj_rec, dict):
        linkage_errors.append("%s: missing 'object' section in compile receipt" % obj_label)
        rec_obj_sha = None
        rec_obj_path = None
    else:
        rec_obj_sha = obj_rec.get("sha256")
        rec_obj_path = obj_rec.get("path")
        if not _is_sha256_hex(rec_obj_sha):
            linkage_errors.append("%s: missing or invalid object.sha256 in compile receipt" % obj_label)
        if not isinstance(rec_obj_path, str) or not rec_obj_path.strip():
            linkage_errors.append("%s: missing object.path in compile receipt" % obj_label)
        if not isinstance(obj_rec.get("size_bytes"), int) or obj_rec["size_bytes"] < 0:
            linkage_errors.append("%s: missing or invalid object.size_bytes in compile receipt" % obj_label)

    if selected_object_sha256 is not None:
        if not _is_sha256_hex(selected_object_sha256):
            linkage_errors.append("%s: invalid link-selected object sha256 %r" % (obj_label, selected_object_sha256))
        elif _is_sha256_hex(rec_obj_sha) and selected_object_sha256 != rec_obj_sha:
            linkage_errors.append(
                "%s: link-selected object sha256 (%s) != compile receipt object sha256 (%s) (stale or substituted object)"
                % (obj_label, selected_object_sha256[:12], rec_obj_sha[:12])
            )

    disk_obj_path = selected_object_path or rec_obj_path
    if disk_obj_path:
        if not os.path.isfile(disk_obj_path):
            linkage_errors.append("%s: compiled/selected object missing on disk (%s)" % (obj_label, disk_obj_path))
        else:
            live_obj_sha = _sha256_file(disk_obj_path)
            if _is_sha256_hex(rec_obj_sha) and live_obj_sha != rec_obj_sha:
                linkage_errors.append(
                    "%s: object on disk (%s) != compile receipt object (%s) (stale or substituted object)"
                    % (obj_label, live_obj_sha[:12], rec_obj_sha[:12])
                )
            if _is_sha256_hex(selected_object_sha256) and live_obj_sha != selected_object_sha256:
                linkage_errors.append(
                    "%s: object on disk (%s) != link-selected object sha256 (%s)"
                    % (obj_label, live_obj_sha[:12], selected_object_sha256[:12])
                )

    blob_verdict = "PASS" if not blob_errors else "FAIL"
    linkage_verdict = "PASS" if (not linkage_errors and not blob_errors) else "FAIL"

    if blob_verdict == "PASS":
        findings.append(_pass("source-blob", "%s: all sources/headers/transforms match declared Git blobs" % obj_label))
    else:
        for e in blob_errors:
            findings.append(_fail("source-blob", e))

    if linkage_verdict == "PASS":
        findings.append(_pass(
            "object-linkage",
            "%s: compile-generated receipt verified (object_sha256=%s, receipt_digest=%s)"
            % (obj_label, rec_obj_sha[:12], rec_digest[:12]),
        ))
    else:
        seen = set(blob_errors)
        for e in linkage_errors:
            if e not in seen:
                findings.append(_fail("object-linkage", e))
                seen.add(e)

    all_missing = list(dict.fromkeys(blob_errors + linkage_errors))
    return findings, {
        "object": obj_label,
        "kind": "new",
        "receipt_path": receipt_path,
        "object_sha256": rec_obj_sha,
        "selected_object_sha256": selected_object_sha256 or rec_obj_sha,
        "source_blob_equality": blob_verdict,
        "source_object_linkage": linkage_verdict,
        "missing": all_missing,
    }


def check_object_provenance(
    manifest_path,
    default_repo=None,
    require_disk_sources=True,
    diagnostic_delivery=False,
    visible_self_check=None,
):
    """Hardened link-wide source->object provenance gate (T1658 / T1660).

    Distinguishes source<->blob equality from source->object linkage.
    Inherited hash-only objects never credit source->object linkage.
    Incomplete coverage prevents global PASS and enumerates every missing item.
    In diagnostic mode (T1660, for corrected profiler / new probe), explicit
    inherited objects labeled 'conservados por hash, sin acreditar' with intact
    hashes prevent global PASS (PARTIAL_DIAGNOSTIC) but do not block diagnostic
    delivery when all new/changed receipts, other gates and visible self-check
    pass.
    Returns (findings, report_dict).
    """
    findings = []
    missing_items = []
    inherited_unproven = []
    git_cache = {}

    try:
        with open(manifest_path, "r", encoding="utf-8-sig") as f:
            manifest = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        msg = "%s: cannot load provenance manifest (%s)" % (manifest_path, exc)
        findings.append(_fail("provenance-gate", msg))
        return findings, {"global_verdict": "FAIL", "delivery_allowed": False, "missing_items": [msg], "objects": {}}

    if not isinstance(manifest, dict):
        msg = "%s: provenance manifest root must be a JSON object" % manifest_path
        findings.append(_fail("provenance-gate", msg))
        return findings, {"global_verdict": "FAIL", "delivery_allowed": False, "missing_items": [msg], "objects": {}}

    # Reject plain v1 hash lists ("files": {...}) that lack compile-generated receipts.
    if "files" in manifest and "linked_objects" not in manifest:
        msg = "%s: plain source/hash list ('files') does not prove source->object linkage; compile-generated receipts and linked_objects are required" % manifest_path
        findings.append(_fail("provenance-gate", msg))
        return findings, {"global_verdict": "FAIL", "delivery_allowed": False, "missing_items": [msg], "objects": {}}

    delivery_mode = "diagnostic" if (diagnostic_delivery or manifest.get("delivery_mode") == "diagnostic") else "strict"
    self_check_ok = bool(visible_self_check) if visible_self_check is not None else bool(manifest.get("visible_self_check"))

    linked_objects = manifest.get("linked_objects")
    objects_spec = manifest.get("objects")
    repo = default_repo or manifest.get("repo")

    if not isinstance(linked_objects, dict) or not linked_objects:
        msg = "%s: manifest must contain non-empty 'linked_objects' mapping every object selected at link time" % manifest_path
        findings.append(_fail("provenance-gate", msg))
        return findings, {"global_verdict": "FAIL", "delivery_allowed": False, "missing_items": [msg], "objects": {}}
    if not isinstance(objects_spec, dict):
        msg = "%s: manifest must contain 'objects' provenance entries" % manifest_path
        findings.append(_fail("provenance-gate", msg))
        return findings, {"global_verdict": "FAIL", "delivery_allowed": False, "missing_items": [msg], "objects": {}}

    manifest_dir = os.path.dirname(os.path.abspath(manifest_path))
    obj_reports = {}
    counts = {
        "total_linked": len(linked_objects),
        "new_proven": 0,
        "new_failed": 0,
        "inherited_hash_only": 0,
        "inherited_hash_failed": 0,
        "uncovered": 0,
    }

    for obj_name in sorted(linked_objects.keys()):
        link_entry = linked_objects[obj_name]
        if not isinstance(link_entry, dict):
            msg = "%s: linked_objects entry must be an object with selected_sha256" % obj_name
            findings.append(_fail("coverage", msg))
            missing_items.append({"object": obj_name, "reason": "invalid_linked_object_entry", "detail": msg})
            counts["uncovered"] += 1
            continue

        sel_sha = link_entry.get("selected_sha256")
        sel_path = link_entry.get("path")
        if sel_path and not os.path.isabs(sel_path):
            sel_path = os.path.join(manifest_dir, sel_path)

        spec = objects_spec.get(obj_name)
        if not isinstance(spec, dict):
            msg = "%s: linked object has no provenance entry (incomplete coverage)" % obj_name
            findings.append(_fail("coverage", msg))
            missing_items.append({"object": obj_name, "reason": "uncovered_linked_object", "detail": msg})
            obj_reports[obj_name] = {
                "object": obj_name,
                "kind": "uncovered",
                "source_blob_equality": "NOT_CHECKED",
                "source_object_linkage": "NOT_PROVEN",
                "missing": [msg],
            }
            counts["uncovered"] += 1
            continue

        kind = spec.get("kind")
        if kind == "new":
            rec_path = spec.get("compile_receipt")
            if not isinstance(rec_path, str) or not rec_path.strip():
                msg = "%s: new object missing compile_receipt path" % obj_name
                findings.append(_fail("object-linkage", msg))
                missing_items.append({"object": obj_name, "reason": "missing_compile_receipt", "detail": msg})
                obj_reports[obj_name] = {
                    "object": obj_name,
                    "kind": "new",
                    "source_blob_equality": "FAIL",
                    "source_object_linkage": "FAIL",
                    "missing": [msg],
                }
                counts["new_failed"] += 1
                continue
            if not os.path.isabs(rec_path):
                rec_path = os.path.join(manifest_dir, rec_path)
            sub_findings, sub_rep = verify_compile_receipt(
                rec_path,
                expected_object_name=obj_name,
                selected_object_sha256=sel_sha,
                selected_object_path=sel_path,
                default_repo=repo,
                require_disk_sources=require_disk_sources,
                git_cache=git_cache,
            )
            findings.extend(sub_findings)
            obj_reports[obj_name] = sub_rep
            if sub_rep["source_blob_equality"] == "PASS" and sub_rep["source_object_linkage"] == "PASS":
                counts["new_proven"] += 1
            else:
                counts["new_failed"] += 1
                for m in sub_rep.get("missing", []):
                    missing_items.append({"object": obj_name, "reason": "compile_receipt_failed", "detail": m})

        elif kind == "inherited":
            exp_sha = spec.get("expected_sha256")
            hash_preserved = _is_sha256_hex(sel_sha) and _is_sha256_hex(exp_sha) and (sel_sha == exp_sha)
            if hash_preserved and sel_path and os.path.isfile(sel_path):
                hash_preserved = (_sha256_file(sel_path) == sel_sha)

            # Optional source<->blob check on recovered historical sources does NOT credit source->object linkage.
            hist_blob_status = "NOT_CHECKED"
            hist_sources = spec.get("historical_sources")
            if isinstance(hist_sources, list) and hist_sources:
                all_hist_ok = True
                for hs_idx, hs in enumerate(hist_sources):
                    ok, h_errs = _verify_file_entry(hs, "%s:historical_source[%d]" % (obj_name, hs_idx), repo, git_cache, require_disk=require_disk_sources)
                    if not ok:
                        all_hist_ok = False
                        for he in h_errs:
                            findings.append(_fail("source-blob", he))
                hist_blob_status = "PASS" if all_hist_ok else "FAIL"
                if all_hist_ok:
                    findings.append(_pass("source-blob", "%s: historical source<->blob equality matched (does NOT prove source->object linkage)" % obj_name))

            if hash_preserved:
                findings.append(_pass("inherited-hash", "%s: conservado por hash, sin acreditar (%s)" % (obj_name, sel_sha[:12])))
            else:
                counts["inherited_hash_failed"] += 1
                h_msg = "%s: inherited object hash mismatch (selected=%r expected=%r)" % (obj_name, sel_sha, exp_sha)
                findings.append(_fail("inherited-hash", h_msg))
                missing_items.append({"object": obj_name, "reason": "inherited_hash_mismatch", "detail": h_msg})

            reason_msg = (
                "%s: conservado por hash, sin acreditar; source->object linkage NOT_PROVEN "
                "(compile-generated receipt missing; blocks global PASS)" % obj_name
            )
            if delivery_mode == "diagnostic" and hash_preserved:
                findings.append(_skip("object-linkage", reason_msg + " [diagnostic exception]"))
            else:
                findings.append(_fail("object-linkage", reason_msg))
            missing_items.append({
                "object": obj_name,
                "reason": "inherited_hash_only_no_linkage",
                "classification": "conservado por hash, sin acreditar",
                "detail": reason_msg,
            })
            inherited_unproven.append({
                "object": obj_name,
                "selected_object_sha256": sel_sha,
                "object_hash_preserved": "PASS" if hash_preserved else "FAIL",
                "classification": "conservado por hash, sin acreditar",
            })
            obj_reports[obj_name] = {
                "object": obj_name,
                "kind": "inherited",
                "classification": "conservado por hash, sin acreditar",
                "selected_object_sha256": sel_sha,
                "expected_object_sha256": exp_sha,
                "object_hash_preserved": "PASS" if hash_preserved else "FAIL",
                "source_blob_equality": hist_blob_status,
                "source_object_linkage": "NOT_PROVEN",
                "missing": [reason_msg],
            }
            counts["inherited_hash_only"] += 1

        else:
            msg = "%s: invalid object kind %r (expected 'new' or 'inherited')" % (obj_name, kind)
            findings.append(_fail("provenance-gate", msg))
            missing_items.append({"object": obj_name, "reason": "invalid_kind", "detail": msg})
            counts["uncovered"] += 1

    if delivery_mode == "diagnostic":
        if self_check_ok:
            findings.append(_pass("self-check", "diagnostic visible self-check declared (visible_self_check=true)"))
        else:
            sc_msg = "diagnostic delivery requires visible_self_check=true (--visible-self-check)"
            findings.append(_fail("self-check", sc_msg))
            missing_items.append({"object": "<delivery>", "reason": "missing_visible_self_check", "detail": sc_msg})

    global_pass = (
        counts["total_linked"] > 0
        and counts["new_proven"] == counts["total_linked"]
        and counts["new_failed"] == 0
        and counts["inherited_hash_only"] == 0
        and counts["inherited_hash_failed"] == 0
        and counts["uncovered"] == 0
        and not missing_items
    )
    diagnostic_partial_allowed = (
        not global_pass
        and delivery_mode == "diagnostic"
        and counts["total_linked"] > 0
        and counts["new_failed"] == 0
        and counts["inherited_hash_failed"] == 0
        and counts["uncovered"] == 0
        and counts["inherited_hash_only"] > 0
        and self_check_ok
    )

    if global_pass:
        global_verdict = "PASS"
        delivery_allowed = True
        findings.append(_pass(
            "coverage",
            "100%% link coverage proven (%d/%d objects with compile-generated source->object linkage)"
            % (counts["new_proven"], counts["total_linked"]),
        ))
    elif diagnostic_partial_allowed:
        global_verdict = "PARTIAL_DIAGNOSTIC"
        delivery_allowed = True
        findings.append(_skip(
            "coverage",
            "partial coverage (%d/%d new proven, %d inherited 'conservados por hash, sin acreditar'): global PASS blocked, diagnostic delivery allowed (T1660)"
            % (counts["new_proven"], counts["total_linked"], counts["inherited_hash_only"]),
        ))
    else:
        global_verdict = "FAIL"
        delivery_allowed = False
        findings.append(_fail(
            "coverage",
            "incomplete source->object linkage (%d/%d proven; new_failed=%d inherited_hash_only=%d inherited_hash_failed=%d uncovered=%d)"
            % (counts["new_proven"], counts["total_linked"], counts["new_failed"], counts["inherited_hash_only"], counts["inherited_hash_failed"], counts["uncovered"]),
        ))

    report = {
        "schema_version": RECEIPT_SCHEMA_VERSION,
        "manifest_path": manifest_path,
        "delivery_mode": delivery_mode,
        "visible_self_check": self_check_ok,
        "global_verdict": global_verdict,
        "delivery_allowed": delivery_allowed,
        "coverage": counts,
        "inherited_unproven_objects": inherited_unproven,
        "objects": obj_reports,
        "missing_items": missing_items,
    }
    return findings, report


def evaluate_historical_effective_sources(effective_sources_path):
    """Evaluate a historical effective-sources.json without ever declaring PASS.

    Distinguishes historical source/replay evidence from compile-generated
    source->object linkage, enumerating every gap that blocks global PASS.
    """
    findings = []
    missing_items = []
    try:
        with open(effective_sources_path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        msg = "%s: cannot load historical effective-sources.json (%s)" % (effective_sources_path, exc)
        findings.append(_fail("historical-eval", msg))
        return findings, {"global_verdict": "FAIL", "status": "HISTORICAL_LOAD_ERROR", "missing_items": [msg]}

    objs = data.get("objects")
    if not isinstance(objs, dict) or not objs:
        msg = "%s: no objects found in effective-sources.json" % effective_sources_path
        findings.append(_fail("historical-eval", msg))
        return findings, {"global_verdict": "FAIL", "status": "HISTORICAL_EMPTY", "missing_items": [msg]}

    obj_reports = {}
    for obj_name in sorted(objs.keys()):
        entry = objs[obj_name]
        obj_sha = entry.get("object_sha256")
        src_sha = entry.get("source_sha256")
        replay_ok = bool(entry.get("generator_replay_byte_match"))
        gaps = [
            "no compile-wrapper generated receipt (producer_kind=compile_wrapper) from original build",
            "no before/after compilation SHA256 pair for sources and included headers",
            "no toolchain binary SHA256/version fingerprint captured at compile time",
            "no verified depfile header closure bound to Git commit blobs",
            "no compile-time binding proving object_sha256 was produced by compile_command without rebuild",
        ]
        findings.append(_pass(
            "historical-evidence",
            "%s: historical snapshot/replay recorded (object_sha256=%s, source_sha256=%s, generator_replay_byte_match=%s)"
            % (obj_name, (obj_sha or "?")[:12], (src_sha or "?")[:12], replay_ok),
        ))
        findings.append(_fail(
            "object-linkage",
            "%s: inherited historical object preserved by hash only; source->object linkage NOT_PROVEN (historical PASS forbidden)"
            % obj_name,
        ))
        missing_items.append({
            "object": obj_name,
            "reason": "historical_inherited_object_no_compile_receipt",
            "missing_proofs": gaps,
        })
        obj_reports[obj_name] = {
            "object": obj_name,
            "kind": "inherited",
            "object_sha256": obj_sha,
            "source_sha256": src_sha,
            "producer_commit": entry.get("producer_commit"),
            "generator_replay_byte_match": replay_ok,
            "source_blob_equality": "HISTORICAL_REPLAY_ONLY" if replay_ok else "NOT_VERIFIED",
            "source_object_linkage": "NOT_PROVEN",
            "missing": gaps,
        }

    findings.append(_fail(
        "coverage",
        "historical evaluation cannot declare PASS: 0/%d objects have compile-generated source->object linkage" % len(objs),
    ))
    report = {
        "schema_version": RECEIPT_SCHEMA_VERSION,
        "input_path": effective_sources_path,
        "historical_status": data.get("status"),
        "global_verdict": "FAIL",
        "verdict_reason": "HISTORICAL_LINKAGE_NOT_PROVEN",
        "coverage": {
            "total_linked": len(objs),
            "new_proven": 0,
            "new_failed": 0,
            "inherited_hash_only": len(objs),
            "uncovered": 0,
        },
        "objects": obj_reports,
        "missing_items": missing_items,
    }
    return findings, report


# --- CLI ---------------------------------------------------------------------

def _sniff_kind(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".nro":
        return "nro"
    if ext == ".elf":
        return "elf"
    if ext == ".a":
        return "ar"
    with open(path, "rb") as f:
        head = f.read(0x20)
    if head[:8] == AR_MAGIC:
        return "ar"
    if head[:4] == b"\x7fELF":
        return "elf"
    if head[0x10:0x14] == NRO_MAGIC:
        return "nro"
    raise ValueError("%s: unrecognized file (expected .nro, .elf or .a)" % path)


def _parse_link_selection(spec):
    if "=" not in spec:
        raise ValueError("invalid --link-selection %r (expected OBJECT_NAME=SHA256)" % (spec,))
    name, sha = spec.split("=", 1)
    name = name.strip()
    sha = sha.strip().lower()
    if not name or not _is_sha256_hex(sha):
        raise ValueError("invalid --link-selection %r (expected OBJECT_NAME=<64-hex-sha256>)" % (spec,))
    return name, sha


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check Switch 2 (libounce/kaiHEN) NRO/ELF compatibility and source->object provenance.")
    ap.add_argument("files", nargs="*", help="zero or more .nro / .elf / .a files")
    ap.add_argument("--title", help="expected NACP title (exact match; default: presence + printable ASCII)")
    ap.add_argument("--author", help="expected NACP author (exact match; default: presence + printable ASCII)")
    ap.add_argument("--version", help="expected NACP version (exact match; default: presence + printable ASCII)")
    ap.add_argument("--expected-build-id", help="expected 32-digit build ID from manifest")
    ap.add_argument("--source-repo", help="Git repository path for source-to-commit verification (default: .)")
    ap.add_argument("--source-commit", help="Git commit/ref to compare against compiled source files")
    ap.add_argument("--source-map", action="append", default=[], help="repeatable GIT_PATH=LOCAL_PATH source<->blob verification pair")
    ap.add_argument("--source-manifest", help="JSON manifest with commit and files {git_path: local_path} (source<->blob only)")
    ap.add_argument("--provenance-manifest", help="hardened v2 JSON manifest verifying compile-generated source->object linkage and link coverage")
    ap.add_argument("--diagnostic-delivery", action="store_true", help="allow diagnostic delivery (T1660) with partial coverage if all new/changed receipts, other gates and visible self-check pass; never declares global PASS")
    ap.add_argument("--visible-self-check", action="store_true", help="declare that visible and functional self-check passed (used with --diagnostic-delivery)")
    ap.add_argument("--compile-receipt", action="append", default=[], help="repeatable compile-generated receipt JSON to verify directly")
    ap.add_argument("--link-selection", action="append", default=[], help="repeatable OBJECT_NAME=SHA256 selected at link time (used with --compile-receipt)")
    ap.add_argument("--historical-effective-sources", help="evaluate historical effective-sources.json without declaring PASS")
    ap.add_argument("--json-out", help="optional path to write structured JSON gate report")
    args = ap.parse_args(argv)

    want_source_check = bool(args.source_commit or args.source_map or args.source_manifest)
    want_hardened_check = bool(args.provenance_manifest or args.compile_receipt or args.historical_effective_sources)
    if not args.files and not want_source_check and not want_hardened_check:
        ap.error("provide at least one .nro/.elf/.a file, --source-commit/--source-manifest, or --provenance-manifest/--compile-receipt/--historical-effective-sources")

    any_fail = False
    partial_diagnostic = False
    json_report = {}

    for path in args.files:
        print("== %s ==" % path)
        try:
            kind = _sniff_kind(path)
        except ValueError as exc:
            print("  FAIL  %s" % exc)
            any_fail = True
            continue

        if kind == "nro":
            findings = check_nro(path, title=args.title, author=args.author, version=args.version, expected_build_id=args.expected_build_id)
        elif kind == "ar":
            findings = check_videocore_archive(path)
        else:
            findings = check_elf(path)
            elf_data, _, sections, _, _, _, sec_name = _read_elf(path)
            findings.append(_check_build_id(elf_data, _elf_build_id(elf_data, sections, sec_name), args.expected_build_id))
        for f in findings:
            print("  %-4s  %-12s  %s" % (f.verdict, f.name, f.detail))
            if f.verdict == "FAIL":
                any_fail = True
        print()

    if want_source_check:
        repo = args.source_repo or "."
        commit = args.source_commit
        pairs = []
        parse_err = None
        try:
            if args.source_manifest:
                m_repo, m_commit, m_pairs = _load_source_manifest(args.source_manifest)
                if not args.source_repo and m_repo:
                    repo = m_repo
                if not commit and m_commit:
                    commit = m_commit
                pairs.extend(m_pairs)
            for spec in args.source_map:
                pairs.append(_parse_source_map_spec(spec))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            parse_err = str(exc)

        print("== source<->blob provenance (%s) ==" % (commit or "<unspecified>"))
        if parse_err is not None:
            findings = [_fail("source-provenance", parse_err)]
        else:
            findings = check_source_provenance(repo, commit, pairs)
        for f in findings:
            print("  %-4s  %-17s  %s" % (f.verdict, f.name, f.detail))
            if f.verdict == "FAIL":
                any_fail = True
        print()

    if args.provenance_manifest:
        print("== source->object provenance gate (%s) ==" % args.provenance_manifest)
        findings, rep = check_object_provenance(
            args.provenance_manifest,
            default_repo=args.source_repo,
            diagnostic_delivery=args.diagnostic_delivery,
            visible_self_check=(True if args.visible_self_check else None),
        )
        json_report["provenance_manifest"] = rep
        for f in findings:
            print("  %-4s  %-17s  %s" % (f.verdict, f.name, f.detail))
            if f.verdict == "FAIL":
                any_fail = True
        if rep.get("global_verdict") == "PARTIAL_DIAGNOSTIC" and rep.get("delivery_allowed"):
            partial_diagnostic = True
        elif not rep.get("delivery_allowed", False):
            any_fail = True
        print()

    if args.compile_receipt:
        link_sel = {}
        parse_err = None
        try:
            for spec in args.link_selection:
                n, s = _parse_link_selection(spec)
                link_sel[n] = s
        except ValueError as exc:
            parse_err = str(exc)
        print("== compile receipts (%d) ==" % len(args.compile_receipt))
        if parse_err is not None:
            print("  FAIL  %-17s  %s" % ("link-selection", parse_err))
            any_fail = True
        else:
            rec_reports = []
            for rpath in args.compile_receipt:
                obj_name = None
                try:
                    with open(rpath, "r", encoding="utf-8-sig") as rf:
                        obj_name = json.load(rf).get("object", {}).get("name")
                except Exception:
                    pass
                sel_sha = link_sel.get(obj_name) if obj_name else None
                findings, rep = verify_compile_receipt(
                    rpath,
                    expected_object_name=obj_name,
                    selected_object_sha256=sel_sha,
                    default_repo=args.source_repo,
                )
                rec_reports.append(rep)
                for f in findings:
                    print("  %-4s  %-17s  %s" % (f.verdict, f.name, f.detail))
                    if f.verdict == "FAIL":
                        any_fail = True
            json_report["compile_receipts"] = rec_reports
        print()

    if args.historical_effective_sources:
        print("== historical effective-sources evaluation (%s) ==" % args.historical_effective_sources)
        findings, rep = evaluate_historical_effective_sources(args.historical_effective_sources)
        json_report["historical_evaluation"] = rep
        for f in findings:
            print("  %-4s  %-19s  %s" % (f.verdict, f.name, f.detail))
            if f.verdict == "FAIL":
                any_fail = True
        print()

    if any_fail:
        final_result = "FAIL"
        delivery_allowed = False
        rc = 1
    elif partial_diagnostic:
        final_result = "PARTIAL_DIAGNOSTIC"
        delivery_allowed = True
        rc = 0
    else:
        final_result = "PASS"
        delivery_allowed = True
        rc = 0

    json_report["global_result"] = final_result
    json_report["delivery_allowed"] = delivery_allowed
    if args.json_out:
        out_dir = os.path.dirname(os.path.abspath(args.json_out))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as jf:
            json.dump(json_report, jf, indent=2, ensure_ascii=True)
            jf.write("\n")

    if final_result == "PARTIAL_DIAGNOSTIC":
        print("RESULT: PARTIAL_DIAGNOSTIC (global PASS blocked; diagnostic delivery allowed)")
    else:
        print("RESULT: %s" % final_result)
    return rc


if __name__ == "__main__":
    sys.exit(main())
