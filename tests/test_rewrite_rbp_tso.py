import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools.rewrite_rbp_tso import rewrite


def function(lines):
    return '_fn_0x10:\n' + lines


class RbpTSOTest(unittest.TestCase):
    def test_gpr_vector_and_rmw(self):
        src = function(''' // 0x10: MOV RBP, RDI
 mov x25, x24
 // 0x13: MOV RAX, [RBP+8]
 ldr x19, [x28, x16]
 // 0x17: VMOVUPS [RBP+0x10], X0
 str q0, [x28, x16]
 // 0x1b: INC [RBP]
 ldrh w0, [x28, x25]
 add w0, w0, #1
 strh w0, [x28, x25]
 // 0x20: MOV RAX, [RBP-0x80]
 ldr x19, [x28, x16]
 // 0x24: VMOVUPS [RBP-0x40], X0
 str q0, [x28, x16]
''')
        out, sites = rewrite(src)
        self.assertEqual(len(sites), 6)
        self.assertIn('ldr x19, [x28, x16]\n dmb ishld\n', out)
        self.assertIn(' dmb ish\n str q0, [x28, x16]', out)
        self.assertEqual(rewrite(out), (out, []))

    def test_pure_frame_unchanged_and_arena_index_ordered(self):
        src = function(''' // 0x10: MOV RBP, RSP
 mov x25, x26
 // 0x13: MOV RAX, [RBP+8]
 ldr x19, [x28, x16]
 // 0x17: VMOVUPS X0, [RBP-0x10]
 ldr q0, [x28, x16]
 // 0x1b: POP RBP
 ldr x25, [x28, x26]
 // 0x1c: RET
 ret
''')
        self.assertEqual(rewrite(src), (src, []))
        src = function(' // 0x10: MOV RAX, [RAX+RBP]\n ldr x19, [x28, x16]\n')
        self.assertEqual(len(rewrite(src)[1]), 1)

    def test_conditional_prologue_proven_frame_unchanged(self):
        src = function(' // 0x10: JE .+30\n b.eq L_fn_0x10_loc_0x40\n'
                       ' // 0x12: MOV RBP, RSP\n mov x25, x26\n'
                       ' // 0x15: VMOVUPS X0, [RBP]\n ldr q0, [x28, x25]\n'
                       ' // 0x19: POP RBP\n ldr x25, [x28, x26]\n'
                       ' // 0x1a: RET\n ret\n'
                       'L_fn_0x10_loc_0x40:\n // 0x40: RET\n ret\n')
        self.assertEqual(rewrite(src), (src, []))

    def test_cfg_bypass_and_post_assignment(self):
        src = function(''' // 0x10: JE .+10
 b.eq L_fn_0x10_loc_0x20
 // 0x12: MOV RBP, RSP
 mov x25, x26
 // 0x15: JMP .+10
 b L_fn_0x10_loc_0x20
L_fn_0x10_loc_0x20:
 // 0x20: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''')
        self.assertEqual(len(rewrite(src)[1]), 1)
        src = function(''' // 0x10: MOV RBP, RSP
 mov x25, x26
 // 0x13: JMP RAX
 cbz x16, L_fn_0x10_loc_0x30
 b _recomp_indirect_jump
L_fn_0x10_loc_0x30:
 // 0x30: Prefix(0xc4) Prefix(0xe2) LOCK ANDN RBP, RCX, RBX
 and x25, x21, x20
 // 0x35: VMOVUPS X0, [RBP]
 ldr q0, [x28, x25]
''')
        self.assertEqual(len(rewrite(src)[1]), 1)

    def test_restored_frame_and_existing_order(self):
        src = function(''' // 0x10: MOV RBP, RSP
 mov x25, x26
 // 0x13: POP RBP
 ldr x25, [x28, x26]
 // 0x14: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''')
        self.assertEqual(len(rewrite(src)[1]), 1)
        src = function(''' // 0x10: MOV RAX, [RBP]
 ldr x19, [x28, x25]
 dmb ishld
 // 0x14: MOV [RBP], RAX
 dmb ish
 str x19, [x28, x25]
 // 0x18: LOCK XADD [RBP], RAX
 ldaddal x19, x19, [x7]
''')
        self.assertEqual(rewrite(src), (src, []))

    def test_no_scratch_or_flags_clobber_crlf_eof(self):
        src = function(' // 0x10: MOV RBP, RDI\n mov x25, x24\n')
        for i in range(31):
            src += f' // 0x{0x20+i*4:x}: MOV RAX, [RBP]\n ldr x{i}, [x28, x16]\n'
        for i in range(32):
            src += f' // 0x{0x200+i*4:x}: VMOVUPS X{i}, [RBP]\n ldr q{i}, [x28, x17]\n'
        src = src.replace('\n', '\r\n')
        out, sites = rewrite(src)
        self.assertEqual(len(sites), 63)
        self.assertEqual(out.replace(' dmb ishld\r\n', ''), src)
        eof = function(' // 0x10: MOV RAX, [RBP]\n ldr x19, [x28, x25]')
        self.assertTrue(rewrite(eof)[0].endswith('\n dmb ishld\n'))

    def test_indirect_entry_cannot_inherit_layout_frame(self):
        src = function(' // 0x10: MOV RBP, RSP\n mov x25, x26\n'
                       ' // 0x13: JMP RAX\n b _recomp_indirect_jump\n'
                       'L_fn_0x10_loc_0x20:\n // 0x20: MOV RAX, [RBP-8]\n ldr x19, [x28, x16]\n')
        self.assertEqual(len(rewrite(src)[1]), 1)
        # Even an apparently direct predecessor cannot prove all dispatch entries.
        self.assertEqual(len(rewrite(src.replace('JMP RAX', 'JMP .+13').replace(
            'b _recomp_indirect_jump', 'b L_fn_0x10_loc_0x20'))[1]), 1)

    def test_numeric_branch_retarget_and_closed_rejection(self):
        src = function(' // 0x10: MOV RAX, [RBP]\n cbz x0, .+8\n'
                       ' str x19, [x28, x16]\n nop\n')
        out, sites = rewrite(src)
        self.assertEqual(len(sites), 1)
        self.assertIn('cbz x0, .Lb1_numeric_', out)
        self.assertRegex(out, r'\.Lb1_numeric_\d+:\n nop')
        self.assertEqual(rewrite(out), (out, []))
        for branch in ['b 8', 'b #8', 'b .+8']:
            test = src.replace('cbz x0, .+8', branch)
            self.assertIn('.Lb1_numeric_', rewrite(test)[0])
        for branch in ['b .+6', 'b .+800']:
            with self.assertRaises(ValueError):
                rewrite(src.replace('cbz x0, .+8', branch))

    def test_unsupported_base_is_rejected_even_in_frame(self):
        src = function(' // 0x10: MOV RBP, RSP\n mov x25, x26\n'
                       ' // 0x13: MOV RAX, [RBP+UNKNOWN]\n ldr x19, [x28, x16]\n')
        with self.assertRaises(ValueError): rewrite(src)
        with self.assertRaises(ValueError):
            rewrite(src.replace('[RBP+UNKNOWN]', '[RBP]').replace('ldr x19, [x28, x16]', 'mystery x19, [x28, x16]'))
        good = src.replace('MOV RBP, RSP', 'MOV RBP, RDI').replace('[RBP+UNKNOWN]', '[RBP+4*RDX-0x430]')
        self.assertEqual(len(rewrite(good)[1]), 1)

    def test_index_materialized_arena_and_address_only(self):
        src = function(' // 0x10: VBROADCASTSS X0, [RAX+RBP]\n'
                       ' add x16, x28, x16\n ld1r {v0.4s}, [x16]\n')
        diag = []
        fixed, sites = rewrite(src, diag)
        self.assertEqual(len(sites), 1)
        self.assertIn('ld1r {v0.4s}, [x16]\n dmb ishld', fixed)
        self.assertEqual(diag[0]['origin'], 'guest_arena_materialized')
        for guest in ['LEA EAX, [8*RBP]', 'PREFETCHW [RAX+4*RBP]']:
            src = function(' // 0x10: ' + guest + '\n nop\n')
            self.assertEqual(rewrite(src), (src, []))
        fake = function(' // 0x10: MOV [RAX+RBP], RDX\n'
                        ' // bl _recomp_guest_context_v2\n mov x6, x16\n'
                        ' ldp x16, x30, [sp], #16\n strb w4, [x6, #0x9c]\n')
        diag = []
        self.assertEqual(rewrite(fake, diag), (fake, []))
        self.assertEqual(diag[0]['origin'], 'indeterminate')
        with self.assertRaises(ValueError):
            rewrite(function(' // 0x10: MOV [RAX+UNKNOWN*RBP], RDX\n str x22, [x28, x16]\n'))

    def test_cli_hash_failure_and_disjoint_output(self):
        script = Path(__file__).resolve().parents[1] / 'tools/rewrite_rbp_tso.py'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder);source = root / 'src';source.mkdir()
            (source/'code_000.s').write_text(function(' // 0x10: MOV RAX, [RBP]\n ldr x19, [x28, x25]\n'))
            inventory = root/'inventory.json';inventory.write_text(json.dumps([dict(name='code_000',source_sha256='wrong')]))
            dest = root/'out'
            r = subprocess.run([sys.executable,str(script),str(source),str(dest),'--inventory',str(inventory)],capture_output=True)
            self.assertNotEqual(r.returncode,0);self.assertFalse(dest.exists())
            inventory.write_text(json.dumps([dict(name='code_000',source_sha256=hashlib.sha256((source/'code_000.s').read_bytes()).hexdigest())]))
            subprocess.run([sys.executable,str(script),str(source),str(dest),'--inventory',str(inventory)],check=True,capture_output=True)
            self.assertEqual(json.loads((dest/'b1-manifest.json').read_text())['barriers'],1)
            self.assertEqual(hashlib.sha256((source/'code_000.s').read_bytes()).hexdigest(),json.loads(inventory.read_text())[0]['source_sha256'])


if __name__ == '__main__':
    unittest.main()
