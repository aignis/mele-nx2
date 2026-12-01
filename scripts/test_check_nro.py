#!/usr/bin/env python3
"""Tests for scripts/check_nro.py.

Run:  python scripts/test_check_nro.py
      python -m unittest scripts.test_check_nro

The core tests build synthetic NROs and ELFs (a valid Switch 2 / libounce +
kaiHEN build and a Switch 1 / libnx-switch_rules build) and assert the checker's
verdicts and failure messages.  Integration tests against the real artifacts are
skipped when those files are absent.
"""

import os
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check_nro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE_NRO = os.path.join(ROOT, "dist", "probe.nro")
RUNTIME_IO_NRO = os.path.join(ROOT, "dist", "runtime-io.nro")
PROBE_ELF = os.path.join(ROOT, "probe", "nro", "probe.elf")
RUNTIME_IO_ELF = os.path.join(ROOT, "runtime", "switch", "runtime-io.elf")


def _put_cstr(buf, off, text, length):
    b = text.encode("utf-8")
    buf[off:off + min(len(b), length)] = b[:length]


def build_nro(*, ounce=True, kaihen=True, dynamic=True,
              title="me1-sw2 probe", author="me1-sw2", version="1.0"):
    """Build a structurally valid NRO with the given markers and NACP.

    The checker locates the ASET/NACP through the ``size`` field at 0x18 and
    scans the whole file for the OUN0 block, the kaiHEN JIT SVC fingerprint and
    the dynamic section, so the segment offsets below are only cosmetic.
    """
    content = bytearray()

    if ounce:
        content += check_nro.OUNCE_MAGIC + struct.pack("<I", 2)  # platform 2
    if kaihen:
        content += check_nro.KAIHEN_JIT_SVC + b"\x00" * 4
        content += b"kaihen status ok\x00"

    content += b"TEXT\x00"

    if dynamic:
        while len(content) % 8:
            content.append(0)
        content += struct.pack("<QQ", 0x6FFFFFFB, 0x08000001)  # DT_FLAGS_1 = NOW|PIE
        content += struct.pack("<QQ", 0x24, 0x1000)            # DT_RELR
        content += struct.pack("<QQ", 0x23, 0x100)             # DT_RELRSZ
        content += struct.pack("<QQ", 0x25, 8)                 # DT_RELRENT
        content += struct.pack("<QQ", 0, 0)                    # DT_NULL

    header = bytearray(0x80)
    struct.pack_into("<I", header, 0x00, 0x14000020)
    struct.pack_into("<I", header, 0x04, 0xF0)
    header[0x08:0x10] = b"HOMEBREW"
    header[0x10:0x14] = b"NRO0"
    struct.pack_into("<I", header, 0x14, 0)
    struct.pack_into("<I", header, 0x18, 0x80 + len(content))  # size -> ASET offset
    struct.pack_into("<I", header, 0x1C, 0)
    struct.pack_into("<I", header, 0x20, 0)
    struct.pack_into("<I", header, 0x24, len(content))
    struct.pack_into("<I", header, 0x28, 0)
    struct.pack_into("<I", header, 0x2C, 0)
    struct.pack_into("<I", header, 0x30, 0)
    struct.pack_into("<I", header, 0x34, 0)
    struct.pack_into("<I", header, 0x38, 0)  # bss_size
    # build_id / padding stay zero.

    nacp = bytearray(0x4000)
    _put_cstr(nacp, 0x000, title, 0x200)
    _put_cstr(nacp, 0x200, author, 0x100)
    _put_cstr(nacp, 0x3060, version, 0x10)

    aset = (
        struct.pack("<II", 0x54455341, 0)          # "ASET", version 0
        + struct.pack("<QQ", 0, 0)                 # icon {off, size}
        + struct.pack("<QQ", 0x38, 0x4000)         # nacp {off, size}
        + struct.pack("<QQ", 0, 0)                 # romfs {off, size}
    )

    return bytes(header) + bytes(content) + aset + bytes(nacp)


def build_elf(*, kaihen=False, jit_undef=False):
    """Minimal ELF64 AArch64 ET_DYN that _read_elf can parse.

    Defines ``__ounce_platform`` (so libounce passes).  ``kaihen=True`` adds a
    defined ``_kaihenJitDispatch`` symbol; ``jit_undef=True`` adds an undefined
    ``__nx_jit_alloc`` reference (uses the JIT but -lkaihen missing).
    """
    shstrtab = b"\x00.symtab\x00.strtab\x00.shstrtab\x00"

    strtab = bytearray(b"\x00")

    def add_str(s):
        nonlocal strtab
        off = len(strtab)
        strtab += s.encode("ascii") + b"\x00"
        return off

    entries = []  # (name_off, shndx)
    entries.append((add_str("__ounce_platform"), 1))
    if kaihen:
        entries.append((add_str("_kaihenJitDispatch"), 1))
    if jit_undef:
        entries.append((add_str("__nx_jit_alloc"), 0))  # SHN_UNDEF

    symtab = bytearray()
    symtab += struct.pack("<IBBHQQ", 0, 0, 0, 0, 0, 0)  # null symbol
    for name_off, shndx in entries:
        symtab += struct.pack("<IBBHQQ", name_off, 0x10, 0, shndx, 0, 0)

    ehdr_size = 64
    symtab_off = ehdr_size
    strtab_off = symtab_off + len(symtab)
    shstrtab_off = strtab_off + len(strtab)
    shoff = (shstrtab_off + len(shstrtab) + 7) & ~7  # 8-byte aligned

    ehdr = bytearray(ehdr_size)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4] = 2   # ELFCLASS64
    ehdr[5] = 1   # little-endian
    ehdr[6] = 1   # EI_VERSION
    struct.pack_into("<H", ehdr, 0x10, 3)      # e_type = ET_DYN
    struct.pack_into("<H", ehdr, 0x12, 183)    # e_machine = EM_AARCH64
    struct.pack_into("<I", ehdr, 0x14, 1)      # e_version
    struct.pack_into("<Q", ehdr, 0x18, 0)      # e_entry
    struct.pack_into("<Q", ehdr, 0x20, 0)      # e_phoff (no program headers)
    struct.pack_into("<Q", ehdr, 0x28, shoff)  # e_shoff
    struct.pack_into("<I", ehdr, 0x30, 0)      # e_flags
    struct.pack_into("<H", ehdr, 0x34, 64)     # e_ehsize
    struct.pack_into("<H", ehdr, 0x36, 56)     # e_phentsize
    struct.pack_into("<H", ehdr, 0x38, 0)      # e_phnum
    struct.pack_into("<H", ehdr, 0x3A, 64)     # e_shentsize
    struct.pack_into("<H", ehdr, 0x3C, 4)      # e_shnum
    struct.pack_into("<H", ehdr, 0x3E, 3)      # e_shstrndx

    def shdr(name_off, sh_type, off, size, link, entsize):
        return struct.pack("<IIQQQQIIQQ", name_off, sh_type, 0, 0, off, size, link, 0, 8, entsize)

    shdrs = bytearray()
    shdrs += shdr(0, 0, 0, 0, 0, 0)                       # [0] null
    shdrs += shdr(1, 2, symtab_off, len(symtab), 2, 24)   # [1] .symtab -> .strtab(2)
    shdrs += shdr(9, 3, strtab_off, len(strtab), 0, 0)    # [2] .strtab
    shdrs += shdr(17, 3, shstrtab_off, len(shstrtab), 0, 0)  # [3] .shstrtab

    out = bytearray()
    out += ehdr
    out += symtab
    out += strtab
    out += shstrtab
    while len(out) % 8:
        out.append(0)
    out += shdrs
    return bytes(out)


def _verdicts(findings):
    return {f.name: f.verdict for f in findings}


def _detail(findings, name):
    for f in findings:
        if f.name == name:
            return f.detail
    return None


class BuildIdentityTest(unittest.TestCase):
    def test_header_identity_and_mismatch(self):
        identity = bytes.fromhex("301e6ce0c70ec35b0febc85cf7b7f439")
        marker = check_nro.BUILD_ID_HEADER_MARKER
        self.assertEqual(check_nro._check_build_id(marker, identity, identity.hex()).verdict, "PASS")
        self.assertEqual(check_nro._check_build_id(marker, identity, "11" * 16).verdict, "FAIL")
        old = b"989e0ecf5c944b07b26bd4017a8b4795\x00sdmc:/me1/runs\x00"
        self.assertEqual(check_nro._check_build_id(old, identity).verdict, "FAIL")
        self.assertEqual(check_nro._check_build_id(b"sdmc:/me1/runs\x00", identity, identity.hex()).verdict, "FAIL")

    def test_nro46_real_mismatch(self):
        path = "/home/icasula/nro-staging-20261127/46-phase0-diag-overlay-ME1.nro"
        if not os.path.isfile(path): self.skipTest("NRO 46 unavailable")
        result = next(f for f in check_nro.check_nro(path) if f.name == "build id")
        self.assertEqual(result.verdict, "FAIL")
        self.assertIn("989e0ecf", result.detail)
        self.assertIn("301e6ce0", result.detail)


class SyntheticNroTest(unittest.TestCase):
    def test_system_registers_allowlist_and_directions(self):
        allowed = [0xd53be020, 0xd53be000, 0xd53b4200, 0xd53b4400,
                   0xd53b4420, 0xd53bd060]
        for base in allowed:
            for direction in (0, 0x200000):
                for rt in (0, 7, 31):
                    word = (base & ~0x200000) | direction | rt
                    self.assertEqual(check_nro._check_nro_sysregs(
                        struct.pack('<I', word), 4, (0, 4)).verdict, 'PASS')
        for word in (0xd53b00e5, 0xd53b0028):
            self.assertEqual(check_nro._check_nro_sysregs(struct.pack('<I', word), 4, (0, 4)).verdict, 'PASS')
        for rt in range(32):
            result = check_nro._check_nro_sysregs(struct.pack('<I', 0xd53bd040 | rt), 4, (0, 4))
            self.assertEqual(result.verdict, 'FAIL')
            self.assertIn('mrs tpidr_el0', result.detail)
            self.assertEqual(check_nro._check_nro_sysregs(struct.pack('<I', 0xd51bd040 | rt), 4, (0, 4)).verdict, 'PASS')
        for word, name in ((0xd53be040, 'cntvct_el0'), (0xd51be047, 'cntvct_el0'),
                           (0xd51b00e5, 'dczid_el0'), (0xd5380000, 'midr_el1'),
                           (0xd51b0028, 'ctr_el0'), (0xd5381000, 'sysreg=')):
            result = check_nro._check_nro_sysregs(struct.pack('<I', word), 4, (0, 4))
            self.assertEqual(result.verdict, 'FAIL')
            self.assertIn(name, result.detail)

    def test_system_register_scan_limits_and_non_register_instructions(self):
        # SVC, DSB and SYS/DC are outside the requested MRS/MSR-register class.
        data = struct.pack('<IIIII', 0xd4000001, 0xd5033f9f, 0xd50b7e28,
                           0xd53be040, 0xd503201f)
        self.assertEqual(check_nro._check_nro_sysregs(data, len(data), (0, 12)).verdict, 'PASS')
        self.assertEqual(check_nro._check_nro_sysregs(data, len(data), (0, 16)).verdict, 'FAIL')
        self.assertEqual(check_nro._check_nro_sysregs(data, len(data), (1, 16)).verdict, 'FAIL')
        self.assertEqual(check_nro._check_nro_sysregs(data, len(data), (0, 24)).verdict, 'FAIL')

    def test_tpidr_el0_in_nro_text_is_rejected(self):
        image = bytearray(build_nro())
        struct.pack_into('<I', image, 0x40, 0xd53bd043)  # mrs x3, tpidr_el0
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'hardware-tls.nro')
            with open(path, 'wb') as f:
                f.write(image)
            result = check_nro.check_nro(path)
        self.assertEqual(_verdicts(result)['sysregs'], 'FAIL')
        self.assertIn('mrs tpidr_el0', _detail(result, 'sysregs'))

    def test_valid_switch2_nro_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "valid.nro")
            with open(path, "wb") as f:
                f.write(build_nro())
            findings = check_nro.check_nro(path)
        self.assertTrue(all(f.ok() for f in findings), findings)
        v = _verdicts(findings)
        self.assertEqual(v["libounce"], "PASS")
        self.assertEqual(v["kaihen"], "PASS")
        self.assertEqual(v["nacp title"], "PASS")
        self.assertEqual(v["nacp author"], "PASS")
        self.assertEqual(v["nacp version"], "PASS")
        self.assertEqual(v["elf type"], "PASS")
        self.assertEqual(v["relr"], "PASS")

    def test_different_title_passes_generic_nacp(self):
        """An NRO with its own (non-probe) title passes the generic NACP check.

        Without --title/--author/--version the checker validates presence and
        printable-ASCII format only, so a legitimate 'me1-sw2 smoke' title is
        not a FAIL.
        """
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "smoke.nro")
            with open(path, "wb") as f:
                f.write(build_nro(title="me1-sw2 smoke", author="me1-sw2", version="1.0"))
            findings = check_nro.check_nro(path)
        self.assertTrue(all(f.ok() for f in findings), findings)
        self.assertEqual(_verdicts(findings)["nacp title"], "PASS")
        self.assertEqual(_detail(findings, "nacp title"), "'me1-sw2 smoke'")

    def test_libnx_switch_rules_nro_fails(self):
        """An NRO built with libnx/switch_rules (no OUN0) fails on libounce.

        Its NACP is well-formed (present + printable ASCII), so the generic
        NACP check passes; libounce is the real discriminator.
        """
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "libnx.nro")
            with open(path, "wb") as f:
                f.write(build_nro(
                    ounce=False, kaihen=False,
                    title="runtime-io", author="Unspecified Author", version="1.0.0",
                ))
            findings = check_nro.check_nro(path)
        self.assertTrue(any(f.verdict == "FAIL" for f in findings), findings)
        v = _verdicts(findings)
        self.assertEqual(v["libounce"], "FAIL")
        self.assertEqual(v["nacp title"], "PASS")
        self.assertEqual(v["nacp author"], "PASS")
        self.assertEqual(v["nacp version"], "PASS")

    def test_failure_message_names_property_and_value(self):
        """With explicit expectations, FAIL messages name property + value."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "libnx.nro")
            with open(path, "wb") as f:
                f.write(build_nro(
                    ounce=False, kaihen=False,
                    title="runtime-io", author="Unspecified Author", version="1.0.0",
                ))
            findings = check_nro.check_nro(
                path, title="me1-sw2 probe", author="me1-sw2", version="1.0",
            )
        libounce = _detail(findings, "libounce")
        self.assertIn("OUN0", libounce)
        self.assertIn("libounce", libounce.lower())
        title = _detail(findings, "nacp title")
        self.assertIn("me1-sw2 probe", title)
        self.assertIn("runtime-io", title)
        author = _detail(findings, "nacp author")
        self.assertIn("me1-sw2", author)
        self.assertIn("Unspecified Author", author)

    def test_wrong_version_reported_with_expected(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "wrongver.nro")
            with open(path, "wb") as f:
                f.write(build_nro(version="9.9"))
            findings = check_nro.check_nro(path, version="1.0")
        detail = _detail(findings, "nacp version")
        self.assertEqual(_verdicts(findings)["nacp version"], "FAIL")
        self.assertIn("9.9", detail)
        self.assertIn("1.0", detail)

    def test_missing_ounce_platform_fails(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "platform1.nro")
            with open(path, "wb") as f:
                # OUN0 present but platform != 2.
                data = bytearray(build_nro())
                idx = data.find(check_nro.OUNCE_MAGIC)
                struct.pack_into("<I", data, idx + 4, 1)
                f.write(bytes(data))
            findings = check_nro.check_nro(path)
        detail = _detail(findings, "libounce")
        self.assertEqual(_verdicts(findings)["libounce"], "FAIL")
        self.assertIn("1", detail)


class SyntheticElfTest(unittest.TestCase):
    def test_elf_without_kaihen_and_no_jit_skips(self):
        """ELF without kaihen symbols and without JIT references -> SKIP."""
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "nojit.elf")
            with open(path, "wb") as f:
                f.write(build_elf())
            findings = check_nro.check_elf(path)
        v = _verdicts(findings)
        self.assertEqual(v["kaihen"], "SKIP")
        self.assertEqual(v["libounce"], "PASS")

    def test_elf_with_kaihen_symbol_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "kaihen.elf")
            with open(path, "wb") as f:
                f.write(build_elf(kaihen=True))
            findings = check_nro.check_elf(path)
        self.assertEqual(_verdicts(findings)["kaihen"], "PASS")

    def test_elf_referencing_jit_but_missing_kaihen_fails(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "jitref.elf")
            with open(path, "wb") as f:
                f.write(build_elf(jit_undef=True))
            findings = check_nro.check_elf(path)
        self.assertEqual(_verdicts(findings)["kaihen"], "FAIL")
        self.assertIn("__nx_jit_alloc", _detail(findings, "kaihen"))


class CliTest(unittest.TestCase):
    def test_exit_code_zero_on_valid_one_on_fail(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_nro.py")
        with tempfile.TemporaryDirectory() as d:
            good = os.path.join(d, "good.nro")
            bad = os.path.join(d, "bad.nro")
            with open(good, "wb") as f:
                f.write(build_nro())
            with open(bad, "wb") as f:
                f.write(build_nro(ounce=False, kaihen=False,
                                  title="runtime-io", author="Unspecified Author", version="1.0.0"))
            r1 = subprocess.run([sys.executable, script, good],
                                capture_output=True, text=True)
            r2 = subprocess.run([sys.executable, script, bad],
                                capture_output=True, text=True)
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        self.assertNotEqual(r2.returncode, 0)

    def test_cli_title_override(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_nro.py")
        with tempfile.TemporaryDirectory() as d:
            smoke = os.path.join(d, "smoke.nro")
            with open(smoke, "wb") as f:
                f.write(build_nro(title="me1-sw2 smoke"))
            # No --title: generic presence/format check -> PASS.
            r1 = subprocess.run([sys.executable, script, smoke],
                                capture_output=True, text=True)
            # --title mismatch -> FAIL, non-zero, message names the value found.
            r2 = subprocess.run([sys.executable, script, smoke,
                                 "--title", "me1-sw2 probe"],
                                capture_output=True, text=True)
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        self.assertNotEqual(r2.returncode, 0)
        self.assertIn("me1-sw2 smoke", r2.stdout)


class RealArtifactTest(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(PROBE_NRO), "dist/probe.nro not present")
    def test_probe_nro_passes(self):
        findings = check_nro.check_nro(PROBE_NRO)
        self.assertTrue(all(f.ok() for f in findings), findings)

    @unittest.skipUnless(os.path.exists(RUNTIME_IO_NRO), "dist/runtime-io.nro not present")
    def test_runtime_io_nro_passes_switch2(self):
        """dist/runtime-io.nro is a real Switch 2 (libounce) build, not a libnx one.

        E1 realigned it to libounce/switch2_rules: OUN0 with platform=2 plus a
        PIE/RELR dynamic section, so the checker must report PASS everywhere
        (except the NRO-only SKIPs for cpu/kaihen, which are not FAILs).
        """
        findings = check_nro.check_nro(RUNTIME_IO_NRO)
        self.assertTrue(all(f.ok() for f in findings), findings)
        v = _verdicts(findings)
        self.assertEqual(v["libounce"], "PASS")
        self.assertIn("platform=2", _detail(findings, "libounce"))
        self.assertEqual(v["elf type"], "PASS")
        self.assertEqual(v["relr"], "PASS")

    @unittest.skipUnless(os.path.exists(PROBE_ELF), "probe.elf not present")
    def test_probe_elf_passes(self):
        findings = check_nro.check_elf(PROBE_ELF)
        self.assertTrue(all(f.ok() for f in findings), findings)

    @unittest.skipUnless(os.path.exists(RUNTIME_IO_ELF), "runtime-io.elf not present")
    def test_runtime_io_elf_passes_switch2_skips_kaihen(self):
        """runtime/switch/runtime-io.elf is a real Switch 2 build.

        It defines __ounce_platform (libounce PASS), is ET_DYN with RELR and
        cortex-a78c, and does not reference the kaiHEN JIT, so kaihen stays a
        SKIP (not a FAIL).
        """
        findings = check_nro.check_elf(RUNTIME_IO_ELF)
        self.assertTrue(all(f.ok() for f in findings), findings)
        v = _verdicts(findings)
        self.assertEqual(v["libounce"], "PASS")
        self.assertEqual(v["elf type"], "PASS")
        self.assertEqual(v["relr"], "PASS")
        self.assertEqual(v["cpu"], "PASS")
        self.assertEqual(v["kaihen"], "SKIP")




def _build_rel_obj(defined_syms, undef_syms=()):
    """Build a minimal ELF64 LE AArch64 ET_REL (.o) with given symbol definitions and machine words.

    defined_syms: list of (name, words_tuple) placed in .text.
    undef_syms: iterable of undefined symbol names.
    """
    text = bytearray()
    sym_entries = []
    strtab = bytearray(b"\x00")

    def add_str(s):
        off = len(strtab)
        strtab.extend(s.encode("utf-8") + b"\x00")
        return off

    # Null symbol
    sym_entries.append((0, 0, 0, 0, 0, 0))
    for name, words in defined_syms:
        val = len(text)
        for w in words:
            text.extend(struct.pack("<I", w))
        sz = len(words) * 4
        sym_entries.append((add_str(name), 0x12, 0, 1, val, sz))  # STB_GLOBAL|STT_FUNC, shndx=1 (.text)
    for name in undef_syms:
        sym_entries.append((add_str(name), 0x10, 0, 0, 0, 0))  # STB_GLOBAL, SHN_UNDEF

    symtab = bytearray()
    for e in sym_entries:
        symtab.extend(struct.pack("<IBBHQQ", *e))

    shstrtab = bytearray(b"\x00.text\x00.symtab\x00.strtab\x00.shstrtab\x00")
    off_text = 64
    off_symtab = (off_text + len(text) + 7) & ~7
    off_strtab = off_symtab + len(symtab)
    off_shstrtab = off_strtab + len(strtab)
    off_shdrs = (off_shstrtab + len(shstrtab) + 7) & ~7

    out = bytearray(off_shdrs + 5 * 64)
    # ELF64 LE header: ET_REL=1, EM_AARCH64=183
    out[0:16] = b"\x7fELF\x02\x01\x01" + b"\x00" * 9
    struct.pack_into("<HHIQQQIHHHHHH", out, 16,
                     1, 183, 1, 0, 0, off_shdrs, 0, 64, 0, 0, 64, 5, 4)
    out[off_text:off_text + len(text)] = text
    out[off_symtab:off_symtab + len(symtab)] = symtab
    out[off_strtab:off_strtab + len(strtab)] = strtab
    out[off_shstrtab:off_shstrtab + len(shstrtab)] = shstrtab

    # Section headers: 0=NULL, 1=.text, 2=.symtab, 3=.strtab, 4=.shstrtab
    shdrs = [
        (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        (1, 1, 6, 0, off_text, len(text), 0, 0, 4, 0),
        (7, 2, 0, 0, off_symtab, len(symtab), 3, 1, 8, 24),
        (15, 3, 0, 0, off_strtab, len(strtab), 0, 0, 1, 0),
        (23, 3, 0, 0, off_shstrtab, len(shstrtab), 0, 0, 1, 0),
    ]
    for i, sh in enumerate(shdrs):
        struct.pack_into("<IIQQQQIIQQ", out, off_shdrs + i * 64, *sh)
    return bytes(out)


def _build_ar(members):
    """Build a GNU ar archive from [(name, mtime_int, payload_bytes), ...]."""
    out = bytearray(check_nro.AR_MAGIC)
    long_tab = bytearray()
    long_offsets = {}
    for name, _mtime, _payload in members:
        if len(name) > 15:
            long_offsets[name] = len(long_tab)
            long_tab.extend(name.encode("utf-8") + b"/\n")
    if long_tab:
        hdr = (
            b"//".ljust(16, b" ")
            + b"0".ljust(12, b" ")
            + b"0".ljust(6, b" ")
            + b"0".ljust(6, b" ")
            + b"0".ljust(8, b" ")
            + str(len(long_tab)).encode("ascii").ljust(10, b" ")
            + b"`\n"
        )
        out.extend(hdr)
        out.extend(long_tab)
        if len(long_tab) & 1:
            out.append(0x0A)
    for name, mtime, payload in members:
        if name in long_offsets:
            field_name = ("/%d" % long_offsets[name]).encode("ascii").ljust(16, b" ")
        else:
            field_name = (name + "/").encode("ascii").ljust(16, b" ")
        hdr = (
            field_name
            + str(mtime).encode("ascii").ljust(12, b" ")
            + b"1000".ljust(6, b" ")
            + b"1000".ljust(6, b" ")
            + b"100644".ljust(8, b" ")
            + str(len(payload)).encode("ascii").ljust(10, b" ")
            + b"`\n"
        )
        out.extend(hdr)
        out.extend(payload)
        if len(payload) & 1:
            out.append(0x0A)
    return bytes(out)


# AArch64 instruction snippets for ExportRenderTarget synthetic tests:
# Legacy: ldrb w3, [x2, #241]; add x2, x2, #0xac; ret
LEGACY_EXPORT_RT_WORDS = (0x3943c443, 0x9102b042, 0xd65f03c0)
# Remapped: ldrb w3, [x2, x3]; cmp w3, #7; add x2, x2, #0xb4; ret
REMAPPED_EXPORT_RT_WORDS = (0x38636843, 0x71001c7f, 0x9102d042, 0xd65f03c0)

BROKEN_COLOR_ARCHIVE = "/home/icasula/e3-t460-color/libshadps4_videocore_sw2.a"
BROKEN_43_ELF = "/home/icasula/e2-t461-nro43-color/runtime/switch/build-43-shepard-color-ME1/43-shepard-color-ME1-nx2.elf"
CLEAN_42_ARCHIVE = "/home/icasula/e2-t451-all-in-one/out/libshadps4_videocore_sw2.a"


class VideoCoreAbiGuardTests(unittest.TestCase):
    """T462 / #671: ABI/ODR and MRT remap guards on archives and ELFs."""

    def _write_tmp(self, data, suffix=".a"):
        fd, path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)
        with open(path, "wb") as f:
            f.write(data)
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))
        return path

    def test_synthetic_uniform_mrt_remap_archive_passes(self):
        sentinel = "me1_videocore_abi_sentinel_v2"
        pc_o = _build_rel_obj([
            ("_ZN6Shader13BuildMrtRemapIN6AmdGpu4RegsEEESt5arrayIhLm8EERKT_", (0xd65f03c0,)),
        ], [sentinel])
        exp_o = _build_rel_obj([
            ("_ZN6Shader3Gcn10Translator18ExportRenderTargetERKNS0_7GcnInstE", REMAPPED_EXPORT_RT_WORDS),
        ], [sentinel])
        spirv_o = _build_rel_obj([("EmitContextC2", (0xd65f03c0,))], [sentinel])
        gp_o = _build_rel_obj([("GraphicsPipelineC2", (0xd65f03c0,))], [sentinel])
        ar = _build_ar([
            ("src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o", 1795650000, pc_o),
            ("src__shader_recompiler__frontend__translate__export.cpp.o", 1795650001, exp_o),
            ("src__shader_recompiler__backend__spirv__spirv_emit_context.cpp.o", 1795650002, spirv_o),
            ("src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o", 1795650003, gp_o),
        ])
        path = self._write_tmp(ar, ".a")
        findings = check_nro.check_videocore_archive(path)
        self.assertTrue(all(f.ok() for f in findings), findings)
        v = _verdicts(findings)
        self.assertEqual(v["ar-abi-mtime"], "PASS")
        self.assertEqual(v["abi-sentinels"], "PASS")
        self.assertEqual(v["mrt-remap-export"], "PASS")

    def test_synthetic_mixed_1970_and_legacy_export_fails(self):
        pc_o = _build_rel_obj([
            ("_ZN6Shader13BuildMrtRemapIN6AmdGpu4RegsEEESt5arrayIhLm8EERKT_", (0xd65f03c0,)),
        ])
        exp_o = _build_rel_obj([
            ("_ZN6Shader3Gcn10Translator18ExportRenderTargetERKNS0_7GcnInstE", LEGACY_EXPORT_RT_WORDS),
        ])
        spirv_o = _build_rel_obj([("EmitContextC2", (0xd65f03c0,))])
        gp_o = _build_rel_obj([("GraphicsPipelineC2", (0xd65f03c0,))])
        ar = _build_ar([
            ("src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o", 1795650000, pc_o),
            ("src__shader_recompiler__frontend__translate__export.cpp.o", 0, exp_o),
            ("src__shader_recompiler__backend__spirv__spirv_emit_context.cpp.o", 0, spirv_o),
            ("src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o", 1795550000, gp_o),
        ])
        path = self._write_tmp(ar, ".a")
        findings = check_nro.check_videocore_archive(path)
        v = _verdicts(findings)
        self.assertEqual(v["ar-abi-mtime"], "FAIL")
        self.assertEqual(v["abi-sentinels"], "FAIL")
        self.assertEqual(v["mrt-remap-export"], "FAIL")

    def test_synthetic_mismatched_abi_sentinels_fails(self):
        pc_o = _build_rel_obj([
            ("_ZN6Shader13BuildMrtRemapIN6AmdGpu4RegsEEESt5arrayIhLm8EERKT_", (0xd65f03c0,)),
        ], ["me1_videocore_abi_sentinel_v2"])
        exp_o = _build_rel_obj([
            ("_ZN6Shader3Gcn10Translator18ExportRenderTargetERKNS0_7GcnInstE", REMAPPED_EXPORT_RT_WORDS),
        ], ["me1_videocore_abi_sentinel_v1"])
        spirv_o = _build_rel_obj([("EmitContextC2", (0xd65f03c0,))], ["me1_videocore_abi_sentinel_v2"])
        gp_o = _build_rel_obj([("GraphicsPipelineC2", (0xd65f03c0,))], ["me1_videocore_abi_sentinel_v2"])
        ar = _build_ar([
            ("src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o", 1795650000, pc_o),
            ("src__shader_recompiler__frontend__translate__export.cpp.o", 1795650001, exp_o),
            ("src__shader_recompiler__backend__spirv__spirv_emit_context.cpp.o", 1795650002, spirv_o),
            ("src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o", 1795650003, gp_o),
        ])
        path = self._write_tmp(ar, ".a")
        findings = check_nro.check_videocore_archive(path)
        v = _verdicts(findings)
        self.assertEqual(v["ar-abi-mtime"], "PASS")
        self.assertEqual(v["abi-sentinels"], "FAIL")
        self.assertEqual(v["mrt-remap-export"], "PASS")

    @unittest.skipUnless(os.path.exists(BROKEN_COLOR_ARCHIVE), "broken e3-t460-color archive not present")
    def test_real_broken_e3_t460_color_archive_must_fail(self):
        """Negative integration test: partial e3-t460-color .a must FAIL ABI/ODR checks."""
        findings = check_nro.check_videocore_archive(BROKEN_COLOR_ARCHIVE)
        v = _verdicts(findings)
        self.assertEqual(v["ar-abi-mtime"], "FAIL", findings)
        self.assertEqual(v["abi-sentinels"], "FAIL", findings)
        self.assertEqual(v["mrt-remap-export"], "FAIL", findings)
        rc = check_nro.main([BROKEN_COLOR_ARCHIVE])
        self.assertEqual(rc, 1)

    @unittest.skipUnless(os.path.exists(BROKEN_43_ELF), "broken 43-shepard-color ELF not present")
    def test_real_broken_43_elf_must_fail_mrt_remap(self):
        findings = check_nro.check_elf(BROKEN_43_ELF)
        v = _verdicts(findings)
        self.assertEqual(v["mrt-remap-export"], "FAIL", findings)

    @unittest.skipUnless(os.path.exists(CLEAN_42_ARCHIVE), "clean 42-all-in-one archive not present")
    def test_real_clean_42_archive_passes(self):
        findings = check_nro.check_videocore_archive(CLEAN_42_ARCHIVE)
        self.assertTrue(all(f.ok() for f in findings), findings)


class TestSourceProvenanceGate(unittest.TestCase):
    """T1637: source-to-commit provenance gate in scripts/check_nro.py."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = os.path.join(self._tmp.name, "repo")
        os.makedirs(os.path.join(self.repo, "runtime", "switch", "savedata"), exist_ok=True)
        subprocess.run(["git", "-C", self.repo, "init"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["git", "-C", self.repo, "config", "core.autocrlf", "false"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.name", "Test"], check=True)
        self.src_bytes = b"/* exact compiled source */\nint provider(void) { return 133; }\n"
        self.repo_src = os.path.join(self.repo, "runtime", "switch", "savedata", "lift_savedata.c")
        with open(self.repo_src, "wb") as f:
            f.write(self.src_bytes)
        subprocess.run(["git", "-C", self.repo, "add", "runtime/switch/savedata/lift_savedata.c"], check=True)
        subprocess.run(
            ["git", "-C", self.repo, "commit", "-m", "initial"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.commit = subprocess.check_output(["git", "-C", self.repo, "rev-parse", "HEAD"], text=True).strip()

    def test_matching_source_passes_cli_and_api(self):
        compiled = os.path.join(self._tmp.name, "compiled_lift_savedata.c")
        with open(compiled, "wb") as f:
            f.write(self.src_bytes)
        findings = check_nro.check_source_provenance(
            self.repo,
            self.commit,
            [("runtime/switch/savedata/lift_savedata.c", compiled)],
        )
        self.assertTrue(all(f.ok() for f in findings), findings)
        rc = check_nro.main([
            "--source-repo", self.repo,
            "--source-commit", self.commit,
            "--source-map", "runtime/switch/savedata/lift_savedata.c=%s" % compiled,
        ])
        self.assertEqual(rc, 0)

    def test_altered_source_fails_cli_and_api(self):
        altered = os.path.join(self._tmp.name, "altered_lift_savedata.c")
        with open(altered, "wb") as f:
            f.write(self.src_bytes.replace(b"133", b"134"))
        findings = check_nro.check_source_provenance(
            self.repo,
            self.commit,
            [("runtime/switch/savedata/lift_savedata.c", altered)],
        )
        self.assertTrue(any(f.verdict == "FAIL" and f.name == "source-provenance" for f in findings), findings)
        rc = check_nro.main([
            "--source-repo", self.repo,
            "--source-commit", self.commit,
            "--source-map", "runtime/switch/savedata/lift_savedata.c=%s" % altered,
        ])
        self.assertEqual(rc, 1)

    def test_manifest_and_combined_nro_checks(self):
        import json as _json
        nro_path = os.path.join(self._tmp.name, "cand.nro")
        with open(nro_path, "wb") as f:
            f.write(build_nro())
        compiled = os.path.join(self._tmp.name, "exact.c")
        with open(compiled, "wb") as f:
            f.write(self.src_bytes)
        manifest = os.path.join(self._tmp.name, "manifest.json")
        with open(manifest, "w", encoding="utf-8") as f:
            _json.dump({
                "repo": self.repo,
                "commit": self.commit,
                "files": {"runtime/switch/savedata/lift_savedata.c": compiled},
            }, f)
        self.assertEqual(check_nro.main([nro_path, "--source-manifest", manifest]), 0)

        # Alter source in place -> combined NRO + provenance check must FAIL
        with open(compiled, "wb") as f:
            f.write(self.src_bytes + b" ")
        self.assertEqual(check_nro.main([nro_path, "--source-manifest", manifest]), 1)

    def test_missing_commit_or_blob_fails(self):
        compiled = os.path.join(self._tmp.name, "exact.c")
        with open(compiled, "wb") as f:
            f.write(self.src_bytes)
        self.assertEqual(check_nro.main([
            "--source-repo", self.repo,
            "--source-commit", "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
            "--source-map", "runtime/switch/savedata/lift_savedata.c=%s" % compiled,
        ]), 1)
        self.assertEqual(check_nro.main([
            "--source-repo", self.repo,
            "--source-commit", self.commit,
            "--source-map", "runtime/switch/savedata/does_not_exist.c=%s" % compiled,
        ]), 1)


class TestHardenedObjectProvenanceGate(unittest.TestCase):
    """T1658: hardened source->object provenance gate, compile receipts and negative tests."""

    def setUp(self):
        import json as _json
        import compile_with_receipt

        self._json = _json
        self._cwr = compile_with_receipt
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

        self.repo = os.path.join(self._tmp.name, "repo")
        os.makedirs(os.path.join(self.repo, "src"), exist_ok=True)
        os.makedirs(os.path.join(self.repo, "tools"), exist_ok=True)
        self.build_dir = os.path.join(self._tmp.name, "build")
        os.makedirs(self.build_dir, exist_ok=True)

        subprocess.run(["git", "-C", self.repo, "init"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["git", "-C", self.repo, "config", "core.autocrlf", "false"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", self.repo, "config", "user.name", "Test"], check=True)

        # Synthetic compiler stub (avoids any ME1 build; writes deterministic .o + .d depfile).
        self.compiler_stub = os.path.join(self._tmp.name, "fake_cc.py")
        with open(self.compiler_stub, "w", encoding="utf-8", newline="\n") as f:
            f.write(
                "import hashlib, os, sys\n"
                "args = sys.argv[1:]\n"
                "if '--version' in args:\n"
                "    print('fake-aarch64-gcc 15.2.0 (T1658 synthetic)')\n"
                "    sys.exit(0)\n"
                "src = args[args.index('-c') + 1]\n"
                "obj = args[args.index('-o') + 1]\n"
                "mf = args[args.index('-MF') + 1] if '-MF' in args else None\n"
                "inc = args[args.index('-I') + 1] if '-I' in args else None\n"
                "data = open(src, 'rb').read()\n"
                "deps = [src]\n"
                "if inc:\n"
                "    hdr = os.path.join(inc, 'common.h')\n"
                "    if os.path.isfile(hdr):\n"
                "        data += open(hdr, 'rb').read()\n"
                "        deps.append(hdr)\n"
                "os.makedirs(os.path.dirname(os.path.abspath(obj)), exist_ok=True)\n"
                "with open(obj, 'wb') as out:\n"
                "    out.write(b'FAKEOBJ:' + hashlib.sha256(data).hexdigest().encode('ascii') + b'\\n')\n"
                "if mf:\n"
                "    with open(mf, 'w', encoding='utf-8') as df:\n"
                "        df.write(obj + ': ' + ' '.join(d.replace(' ', '\\\\ ') for d in deps) + '\\n')\n"
            )

        self.hdr_path = os.path.join(self.repo, "src", "common.h")
        self.src_path = os.path.join(self.repo, "src", "direct.c")
        self.base_path = os.path.join(self.repo, "src", "session_base.c")
        self.gen_script = os.path.join(self.repo, "tools", "overlay_gen.py")

        with open(self.hdr_path, "wb") as f:
            f.write(b"#define PROBE_TAG 1658\n")
        with open(self.src_path, "wb") as f:
            f.write(b"#include \"common.h\"\nint direct_fn(void) { return PROBE_TAG; }\n")
        with open(self.base_path, "wb") as f:
            f.write(b"int session_fn(void) { return 1; }\n")
        with open(self.gen_script, "w", encoding="utf-8", newline="\n") as f:
            f.write(
                "import sys\n"
                "src = open(sys.argv[1], 'rb').read()\n"
                "with open(sys.argv[2], 'wb') as out:\n"
                "    out.write(b'/* generated overlay */\\n' + src.replace(b'return 1;', b'return 2;'))\n"
            )

        subprocess.run(
            ["git", "-C", self.repo, "add", "src/common.h", "src/direct.c", "src/session_base.c", "tools/overlay_gen.py"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", self.repo, "commit", "-m", "t1658 fixture"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.commit = subprocess.check_output(["git", "-C", self.repo, "rev-parse", "HEAD"], text=True).strip()

    def _compile_direct(self, name="direct.o"):
        obj = os.path.join(self.build_dir, name)
        dep = os.path.join(self.build_dir, name + ".d")
        rec = os.path.join(self.build_dir, name + ".receipt.json")
        receipt, rc, _, stderr = self._cwr.compile_with_receipt(
            object_path=obj,
            object_name=name,
            receipt_path=rec,
            command=[sys.executable, self.compiler_stub, "-I", os.path.join(self.repo, "src"), "-MF", dep, "-c", self.src_path, "-o", obj],
            source_repo=self.repo,
            source_commit=self.commit,
            sources=[("src/direct.c", self.src_path)],
            depfile=dep,
            depfile_repo_root=self.repo,
        )
        self.assertEqual(rc, 0, stderr)
        return obj, rec, receipt

    def _compile_transformed(self, name="overlay.o"):
        gen_out = os.path.join(self.build_dir, "overlay_session.c")
        obj = os.path.join(self.build_dir, name)
        rec = os.path.join(self.build_dir, name + ".receipt.json")
        tr_spec = {
            "name": "overlay_gen",
            "command": [sys.executable, self.gen_script, self.base_path, gen_out],
            "script": {
                "repo": self.repo,
                "commit": self.commit,
                "git_path": "tools/overlay_gen.py",
                "local_path": self.gen_script,
            },
            "inputs": [{
                "repo": self.repo,
                "commit": self.commit,
                "git_path": "src/session_base.c",
                "local_path": self.base_path,
            }],
            "outputs": [gen_out],
        }
        receipt, rc, _, stderr = self._cwr.compile_with_receipt(
            object_path=obj,
            object_name=name,
            receipt_path=rec,
            command=[sys.executable, self.compiler_stub, "-c", gen_out, "-o", obj],
            source_repo=self.repo,
            source_commit=self.commit,
            generated_sources=[gen_out],
            transform_specs=[tr_spec],
        )
        self.assertEqual(rc, 0, stderr)
        return obj, rec, receipt

    def _write_manifest(self, data, filename="provenance-manifest.json"):
        p = os.path.join(self.build_dir, filename)
        with open(p, "w", encoding="utf-8") as f:
            self._json.dump(data, f, indent=2)
        return p

    def _read_json(self, path):
        with open(path, "r", encoding="utf-8-sig") as f:
            return self._json.load(f)

    def _read_bytes(self, path):
        with open(path, "rb") as f:
            return f.read()

    def test_positive_direct_and_transformed_objects_pass(self):
        obj1, rec1, r1 = self._compile_direct()
        obj2, rec2, r2 = self._compile_transformed()
        manifest = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "overlay.o": {"path": obj2, "selected_sha256": r2["object"]["sha256"]},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "overlay.o": {"kind": "new", "compile_receipt": rec2},
            },
        })
        out_json = os.path.join(self.build_dir, "gate-pass.json")
        rc = check_nro.main(["--provenance-manifest", manifest, "--json-out", out_json])
        self.assertEqual(rc, 0)
        rep = self._read_json(out_json)
        self.assertEqual(rep["global_result"], "PASS")
        pm = rep["provenance_manifest"]
        self.assertEqual(pm["coverage"]["new_proven"], 2)
        self.assertEqual(pm["missing_items"], [])
        self.assertEqual(pm["objects"]["direct.o"]["source_blob_equality"], "PASS")
        self.assertEqual(pm["objects"]["direct.o"]["source_object_linkage"], "PASS")
        self.assertEqual(pm["objects"]["overlay.o"]["source_object_linkage"], "PASS")

    def test_negative_altered_source_and_header_fail(self):
        obj1, rec1, r1 = self._compile_direct()
        manifest = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": rec1}},
        })
        # Alter source 1 byte on disk -> FAIL
        orig_src = self._read_bytes(self.src_path)
        with open(self.src_path, "wb") as f:
            f.write(orig_src + b" ")
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest]), 1)
        with open(self.src_path, "wb") as f:
            f.write(orig_src)

        # Alter included header 1 byte on disk -> FAIL
        orig_hdr = self._read_bytes(self.hdr_path)
        with open(self.hdr_path, "wb") as f:
            f.write(orig_hdr.replace(b"1658", b"9999"))
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest]), 1)
        with open(self.hdr_path, "wb") as f:
            f.write(orig_hdr)

        # Mutated during compile (sha256_before != sha256_after, even if digest recomputed) -> FAIL
        mut_rec = self._read_json(rec1)
        mut_rec["sources"][0]["sha256_before"] = "0" * 64
        mut_rec["receipt_digest_sha256"] = check_nro.compute_receipt_digest(mut_rec)
        mut_path = os.path.join(self.build_dir, "mutated.receipt.json")
        with open(mut_path, "w", encoding="utf-8") as f:
            self._json.dump(mut_rec, f)
        manifest_mut = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": mut_path}},
        }, "manifest-mut.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest_mut]), 1)

    def test_negative_stale_or_substituted_object_fails(self):
        obj1, rec1, r1 = self._compile_direct()
        # Case A: Linker selects a different (stale/substituted) object hash -> FAIL
        manifest_sub = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": "a" * 64}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": rec1}},
        }, "manifest-sub.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest_sub]), 1)

        # Case B: Object on disk overwritten after compile -> FAIL
        manifest_disk = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": rec1}},
        }, "manifest-disk.json")
        with open(obj1, "wb") as f:
            f.write(b"STALE_OBJECT_BYTES")
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest_disk]), 1)

    def test_negative_inherited_object_and_incomplete_coverage_block_global_pass(self):
        obj1, rec1, r1 = self._compile_direct()
        inherited_obj = os.path.join(self.build_dir, "lift_session.o")
        with open(inherited_obj, "wb") as f:
            f.write(b"INHERITED_PREBUILT_OBJECT")
        inh_sha = check_nro._sha256_file(inherited_obj)

        manifest = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "lift_session.o": {"path": inherited_obj, "selected_sha256": inh_sha},
                "uncovered.o": {"path": inherited_obj, "selected_sha256": inh_sha},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "lift_session.o": {
                    "kind": "inherited",
                    "expected_sha256": inh_sha,
                    "historical_sources": [{
                        "origin": "git",
                        "repo": self.repo,
                        "commit": self.commit,
                        "git_path": "src/session_base.c",
                        "git_blob_sha256": check_nro._sha256_file(self.base_path),
                        "local_path": self.base_path,
                        "sha256_before": check_nro._sha256_file(self.base_path),
                        "sha256_after": check_nro._sha256_file(self.base_path),
                    }],
                },
            },
        }, "manifest-incomplete.json")

        findings, rep = check_nro.check_object_provenance(manifest)
        self.assertEqual(rep["global_verdict"], "FAIL")
        self.assertEqual(rep["objects"]["lift_session.o"]["source_blob_equality"], "PASS")
        self.assertEqual(rep["objects"]["lift_session.o"]["source_object_linkage"], "NOT_PROVEN")
        self.assertEqual(rep["objects"]["uncovered.o"]["kind"], "uncovered")
        missing_objs = {m["object"] for m in rep["missing_items"]}
        self.assertIn("lift_session.o", missing_objs)
        self.assertIn("uncovered.o", missing_objs)
        self.assertEqual(check_nro.main(["--provenance-manifest", manifest]), 1)

    def test_negative_incomplete_receipt_fails(self):
        obj1, rec1, r1 = self._compile_direct()
        # Drop toolchain.compiler_sha256 and drop depfile header from headers
        inc = self._read_json(rec1)
        inc["toolchain"].pop("compiler_sha256", None)
        inc["headers"] = []
        inc["receipt_digest_sha256"] = check_nro.compute_receipt_digest(inc)
        inc_path = os.path.join(self.build_dir, "incomplete.receipt.json")
        with open(inc_path, "w", encoding="utf-8") as f:
            self._json.dump(inc, f)
        manifest = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": inc_path}},
        }, "manifest-inc.json")
        _, rep = check_nro.check_object_provenance(manifest)
        self.assertEqual(rep["global_verdict"], "FAIL")
        details = " ".join(m["detail"] for m in rep["missing_items"])
        self.assertIn("compiler_sha256", details)
        self.assertIn("depfile header omitted", details)

    def test_negative_omitted_transformation_fails(self):
        obj2, rec2, r2 = self._compile_transformed()
        omit = self._read_json(rec2)
        omit["transformations"] = []
        omit["receipt_digest_sha256"] = check_nro.compute_receipt_digest(omit)
        omit_path = os.path.join(self.build_dir, "omit-tr.receipt.json")
        with open(omit_path, "w", encoding="utf-8") as f:
            self._json.dump(omit, f)
        manifest = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"overlay.o": {"path": obj2, "selected_sha256": r2["object"]["sha256"]}},
            "objects": {"overlay.o": {"kind": "new", "compile_receipt": omit_path}},
        }, "manifest-omit-tr.json")
        _, rep = check_nro.check_object_provenance(manifest)
        self.assertEqual(rep["global_verdict"], "FAIL")
        details = " ".join(m["detail"] for m in rep["missing_items"])
        self.assertIn("omitted transformation", details)

    def test_negative_manual_hash_list_and_hand_edited_receipt_fail(self):
        # 1. Plain v1 hash list rejected by hardened gate
        v1_manifest = self._write_manifest({
            "repo": self.repo,
            "commit": self.commit,
            "files": {"src/direct.c": self.src_path},
        }, "v1-hash-list.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", v1_manifest]), 1)

        # 2. Hand-edited hash inside compile receipt (digest mismatch)
        obj1, rec1, r1 = self._compile_direct()
        edited = self._read_json(rec1)
        edited["object"]["size_bytes"] += 1
        edited_path = os.path.join(self.build_dir, "hand-edited.receipt.json")
        with open(edited_path, "w", encoding="utf-8") as f:
            self._json.dump(edited, f)
        m_edit = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": edited_path}},
        }, "manifest-hand-edit.json")
        _, rep_edit = check_nro.check_object_provenance(m_edit)
        self.assertEqual(rep_edit["global_verdict"], "FAIL")
        self.assertIn("receipt_digest_sha256 mismatch", " ".join(m["detail"] for m in rep_edit["missing_items"]))

        # 3. producer_kind="manual" rejected even with recomputed digest
        manual = self._read_json(rec1)
        manual["producer_kind"] = "manual"
        manual["receipt_digest_sha256"] = check_nro.compute_receipt_digest(manual)
        manual_path = os.path.join(self.build_dir, "manual.receipt.json")
        with open(manual_path, "w", encoding="utf-8") as f:
            self._json.dump(manual, f)
        m_man = self._write_manifest({
            "schema_version": "2.0",
            "repo": self.repo,
            "linked_objects": {"direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]}},
            "objects": {"direct.o": {"kind": "new", "compile_receipt": manual_path}},
        }, "manifest-manual.json")
        _, rep_man = check_nro.check_object_provenance(m_man)
        self.assertEqual(rep_man["global_verdict"], "FAIL")
        self.assertIn("not compile-generated", " ".join(m["detail"] for m in rep_man["missing_items"]))

    def test_historical_effective_sources_never_declares_pass(self):
        hist_path = os.path.join(self.build_dir, "effective-sources.json")
        with open(hist_path, "w", encoding="utf-8") as f:
            self._json.dump({
                "task": "T1653",
                "status": "RECOVERED_WITH_HISTORICAL_COMMAND_AND_OBJECT_CHAIN_NO_REBUILD",
                "objects": {
                    "lift_session.o": {
                        "object_sha256": "13c0664ecd48b1286894a2891a0d19f8b3595759dcaef0b6c2629f290ba0c770",
                        "source_sha256": "9419cf4d73573e94b93a724f9146992612f9696c8fe23d9bd4019dbf911031ec",
                        "producer_commit": "7b03bfb361cdf2e60a0d4323da28db232cdb5483",
                        "generator_replay_byte_match": True,
                    },
                    "guest_context.o": {
                        "object_sha256": "bfdd59d76a2028f22366e99b052808ad56b936b96d40628b10c5c685452480f1",
                        "source_sha256": "c4e3ef320962f435fc2cfbeada3fdf5f78c0d874c32a2baabf49342867713c8c",
                        "producer_commit": "7b03bfb361cdf2e60a0d4323da28db232cdb5483",
                        "generator_replay_byte_match": True,
                    },
                },
            }, f)
        out_json = os.path.join(self.build_dir, "hist-eval.json")
        rc = check_nro.main(["--historical-effective-sources", hist_path, "--json-out", out_json])
        self.assertEqual(rc, 1)
        rep = self._read_json(out_json)
        self.assertEqual(rep["global_result"], "FAIL")
        he = rep["historical_evaluation"]
        self.assertEqual(he["global_verdict"], "FAIL")
        self.assertEqual(he["verdict_reason"], "HISTORICAL_LINKAGE_NOT_PROVEN")
        self.assertEqual(he["objects"]["lift_session.o"]["source_object_linkage"], "NOT_PROVEN")
        self.assertEqual(he["objects"]["guest_context.o"]["source_object_linkage"], "NOT_PROVEN")
        self.assertEqual({m["object"] for m in he["missing_items"]}, {"lift_session.o", "guest_context.o"})

    def test_diagnostic_partial_coverage_allows_delivery_without_global_pass(self):
        obj1, rec1, r1 = self._compile_direct()
        inherited_obj = os.path.join(self.build_dir, "lift_session.o")
        with open(inherited_obj, "wb") as f:
            f.write(b"INHERITED_PREBUILT_OBJECT_T1660")
        inh_sha = check_nro._sha256_file(inherited_obj)

        nro_path = os.path.join(self.build_dir, "diag-cand.nro")
        with open(nro_path, "wb") as f:
            f.write(build_nro())

        manifest = self._write_manifest({
            "schema_version": "2.0",
            "delivery_mode": "diagnostic",
            "visible_self_check": True,
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "lift_session.o": {"path": inherited_obj, "selected_sha256": inh_sha},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "lift_session.o": {"kind": "inherited", "expected_sha256": inh_sha},
            },
        }, "manifest-diag-ok.json")

        out_json = os.path.join(self.build_dir, "diag-ok.json")
        rc = check_nro.main([nro_path, "--provenance-manifest", manifest, "--json-out", out_json])
        self.assertEqual(rc, 0)
        rep = self._read_json(out_json)
        self.assertEqual(rep["global_result"], "PARTIAL_DIAGNOSTIC")
        self.assertTrue(rep["delivery_allowed"])
        pm = rep["provenance_manifest"]
        self.assertEqual(pm["global_verdict"], "PARTIAL_DIAGNOSTIC")
        self.assertTrue(pm["delivery_allowed"])
        self.assertEqual(pm["objects"]["lift_session.o"]["source_object_linkage"], "NOT_PROVEN")
        self.assertEqual(pm["objects"]["lift_session.o"]["classification"], "conservado por hash, sin acreditar")
        self.assertEqual([x["object"] for x in pm["inherited_unproven_objects"]], ["lift_session.o"])
        self.assertEqual([m["object"] for m in pm["missing_items"]], ["lift_session.o"])

    def test_diagnostic_mode_blocks_without_self_check_or_on_failures(self):
        obj1, rec1, r1 = self._compile_direct()
        inherited_obj = os.path.join(self.build_dir, "lift_session.o")
        with open(inherited_obj, "wb") as f:
            f.write(b"INHERITED_PREBUILT_OBJECT_T1660")
        inh_sha = check_nro._sha256_file(inherited_obj)

        # 1. Missing visible_self_check -> blocks diagnostic delivery (FAIL, exit 1)
        m_no_sc = self._write_manifest({
            "schema_version": "2.0",
            "delivery_mode": "diagnostic",
            "visible_self_check": False,
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "lift_session.o": {"path": inherited_obj, "selected_sha256": inh_sha},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "lift_session.o": {"kind": "inherited", "expected_sha256": inh_sha},
            },
        }, "manifest-diag-nosc.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", m_no_sc]), 1)
        # Same manifest with --visible-self-check on CLI -> allowed (PARTIAL_DIAGNOSTIC, exit 0)
        self.assertEqual(check_nro.main(["--provenance-manifest", m_no_sc, "--visible-self-check"]), 0)

        # 2. Uncovered linked object (not explicitly listed as inherited) -> blocks (exit 1)
        m_uncov = self._write_manifest({
            "schema_version": "2.0",
            "delivery_mode": "diagnostic",
            "visible_self_check": True,
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "lift_session.o": {"path": inherited_obj, "selected_sha256": inh_sha},
                "hidden.o": {"path": inherited_obj, "selected_sha256": inh_sha},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "lift_session.o": {"kind": "inherited", "expected_sha256": inh_sha},
            },
        }, "manifest-diag-uncov.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", m_uncov]), 1)

        # 3. Inherited object hash mismatch -> blocks (exit 1)
        m_bad_inh = self._write_manifest({
            "schema_version": "2.0",
            "delivery_mode": "diagnostic",
            "visible_self_check": True,
            "repo": self.repo,
            "linked_objects": {
                "direct.o": {"path": obj1, "selected_sha256": r1["object"]["sha256"]},
                "lift_session.o": {"path": inherited_obj, "selected_sha256": inh_sha},
            },
            "objects": {
                "direct.o": {"kind": "new", "compile_receipt": rec1},
                "lift_session.o": {"kind": "inherited", "expected_sha256": "f" * 64},
            },
        }, "manifest-diag-badinh.json")
        self.assertEqual(check_nro.main(["--provenance-manifest", m_bad_inh]), 1)

        # 4. Failing NRO gate combined with diagnostic partial provenance -> blocks (exit 1)
        bad_nro = os.path.join(self.build_dir, "bad-switch1.nro")
        with open(bad_nro, "wb") as f:
            f.write(build_nro(ounce=False))
        self.assertEqual(check_nro.main([bad_nro, "--provenance-manifest", m_no_sc, "--visible-self-check"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
