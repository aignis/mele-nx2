"""Regression tests for fail-closed call and register classification."""
import unittest
from audit_chain import parse, closure


class ChainGate(unittest.TestCase):
    def gate(self, body):
        return closure(parse(body), 'entry')

    def test_relocation_supersedes_placeholder_and_closes(self):
        report = self.gate('''00000000 <entry>:
 0: 94000000 bl 0 <entry>
 0: R_AARCH64_CALL26 .text.helper
 4: d65f03c0 ret
00000000 <helper>:
 0: b9000001 str w1, [x0]
 4: d65f03c0 ret
''')
        self.assertEqual(report['status'], 'PASS_SCALAR_CLOSED_CHAIN')
        self.assertEqual(report['reachable'], ['entry', 'helper'])

    def test_external_tail_call_and_addend_fail_closed(self):
        for target in ('memcpy', '.text.helper+0x4'):
            report = self.gate(f'''00000000 <entry>:
 0: 14000000 b 0 <entry>
 0: R_AARCH64_JUMP26 {target}
''')
            self.assertEqual(report['status'], 'NOT_ELIGIBLE')
            self.assertTrue(report['unresolved'])

    def test_vectors_fp_controls_and_unknown(self):
        for instruction in ('ldr q0, [x0]', 'stp d8, d9, [sp]', 'movi v31.16b, #0',
                            'mrs x0, fpcr', 'msr fpsr, x1', 'fadd s0, s1, s2', '.inst 0xffffffff'):
            with self.subTest(instruction=instruction):
                self.assertEqual(self.gate('00000000 <entry>:\n 0: 00000000 '+instruction)['status'], 'NOT_ELIGIBLE')

    def test_indirect_and_missing_roots(self):
        for instruction in ('blr x16', 'br x17'):
            self.assertTrue(self.gate('00000000 <entry>:\n 0: 00000000 '+instruction)['indirect'])
        self.assertEqual(closure({}, 'missing')['status'], 'NOT_ELIGIBLE')

    def test_local_branch_and_recursion(self):
        report = self.gate('''00000000 <entry>:
 0: 14000002 b 8 <entry+0x8>
 4: 94000000 bl 0 <entry>
 6: 54000001 b.ne b24 <entry+0xb24>
 8: d65f03c0 ret
''')
        self.assertEqual(report['status'], 'PASS_SCALAR_CLOSED_CHAIN')


if __name__ == '__main__':
    unittest.main()
