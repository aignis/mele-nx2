"""Tests for tools/rewrite_flagm2.py.

The equivalence test builds a static AArch64 program from the exact sequences the transformer
emits and runs it with qemu-aarch64-static -cpu max (which has FEAT_FlagM2), comparing
AXFLAG/XAFLAG against the replacement for all 16 NZCV values.  Requires WSL with
aarch64-linux-gnu-gcc and qemu-aarch64-static; skipped otherwise.
Run: python -m unittest tests/test_rewrite_flagm2.py
"""
import importlib.util
import os
import shutil
import subprocess
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("rewrite_flagm2", ROOT / "tools" / "rewrite_flagm2.py")
rf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rf)


def c_program():
    def body(seq):
        return "".join('        "%s\\n"\n' % s for s in seq)
    funcs = []
    for name, native, seq in (("ax", "axflag", rf.AXFLAG_SEQ), ("xa", "xaflag", rf.XAFLAG_SEQ)):
        for kind, code in (("native", '        "%s\\n"\n' % native), ("emul", body(seq))):
            funcs.append(
                "static uint64_t %s_%s(uint64_t v) {\n"
                "    uint64_t r;\n"
                "    __asm__ volatile(\n"
                '        "msr nzcv, %%1\\n"\n'
                "%s"
                '        "mrs %%0, nzcv\\n"\n'
                '        : "=r"(r) : "r"(v) : "x7", "x16", "x17", "cc");\n'
                "    return r;\n}\n" % (name, kind, code))
    return (
        "#include <stdint.h>\n#include <stdio.h>\n" + "".join(funcs) +
        "int main(void) {\n"
        "    int ok = 0;\n"
        "    for (uint64_t i = 0; i < 16; i++) {\n"
        "        uint64_t v = i << 28;\n"
        "        uint64_t a = ax_native(v), b = ax_emul(v), c = xa_native(v), d = xa_emul(v);\n"
        "        printf(\"nzcv=%x axflag=%x seq=%x xaflag=%x seq=%x\\n\", (unsigned)i,\n"
        "               (unsigned)(a >> 28), (unsigned)(b >> 28), (unsigned)(c >> 28), (unsigned)(d >> 28));\n"
        "        ok += (a == b) + (c == d);\n"
        "    }\n"
        "    printf(\"MATCH %d/32\\n\", ok);\n"
        "    return ok == 32 ? 0 : 1;\n}\n")


def wsl_path(p):
    p = str(p.resolve()).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


class RewriteTest(unittest.TestCase):
    def test_rewrite_dead_scratch(self):
        text = ("_fn_0x10:\n    fcmp s0, s2\n    cset w2, vs\n    axflag\n    rmif x2, #0, #1\n"
                "    // 0x1: CMOVAE\n    csel x15, x21, x15, cs\n    mov x16, x24\n"
                "    add x7, x16, #3\n    mrs x17, nzcv\n    ret\n")
        stats, problems = Counter(), []
        out = rf.rewrite(text, "t.s", stats, problems)
        self.assertEqual(problems, [])
        self.assertNotIn("    axflag\n", out)
        for s in rf.AXFLAG_SEQ:
            self.assertIn("    " + s + "\n", out)
        self.assertIn("    rmif x2, #0, #1\n", out)

    def test_rewrite_detects_live_scratch(self):
        text = ("_fn_0x20:\n    axflag\n    cbz x1, L_a\n    mov x17, #1\nL_a:\n"
                "    add x1, x17, #1\n    ret\n")
        stats, problems = Counter(), []
        rf.rewrite(text, "t.s", stats, problems)
        self.assertEqual(len(problems), 1)

    def test_lse_destination_is_a_write(self):
        text = ("_fn_0x30:\n    axflag\n    rmif x2, #0, #1\n    mov x7, #0\n"
                "    ldaddal w19, w17, [x16]\n    cmn w17, w19\n    ret\n")
        stats, problems = Counter(), []
        rf.rewrite(text, "t.s", stats, problems)
        self.assertEqual(problems, [])

    def test_xaflag_does_not_touch_guest_registers(self):
        for s in rf.XAFLAG_SEQ + rf.AXFLAG_SEQ:
            regs = set(rf.REG.findall(s))
            self.assertTrue(regs <= {"7", "16", "17"}, s)

    @unittest.skipUnless(shutil.which("wsl.exe") or shutil.which("wsl"), "needs WSL")
    def test_equivalence_all_nzcv_qemu_max(self):
        work = ROOT / "out" / "test-flagm2"
        work.mkdir(parents=True, exist_ok=True)
        (work / "flagm2_equiv.c").write_text(c_program(), encoding="utf-8", newline="\n")
        d = wsl_path(work)
        cmd = ("cd '%s' && aarch64-linux-gnu-gcc -O1 -static -march=armv8.5-a flagm2_equiv.c -o flagm2_equiv"
               " && qemu-aarch64-static -cpu max ./flagm2_equiv" % d)
        r = subprocess.run(["wsl.exe", "-e", "bash", "-lc", cmd], capture_output=True, text=True)
        (work / "flagm2_equiv.out").write_text(r.stdout + r.stderr, encoding="utf-8")
        print(r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("MATCH 32/32", r.stdout)


if __name__ == "__main__":
    unittest.main()
