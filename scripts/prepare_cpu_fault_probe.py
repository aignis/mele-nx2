"""Extract the actual generated stub macro and generate a full PAUSE state check."""
import pathlib
import sys

generated, build = map(pathlib.Path, sys.argv[1:])
text = generated.read_text()
start = text.index('    .macro RECOMP_STUB name')
end = text.index('    .data', start)
stubs = text[start:end]
assert 'RECOMP_STUB _recomp_spin_pause\n' not in stubs
assert 'RECOMP_STUB _recomp_unsupported_instruction\n' not in stubs
assert 'b lift_stub_common' in stubs
(build / 'helpers.S').write_text('.text\n' + stubs)

# Save all host callee-saved state, compare every guest GPR and SIMD register
# around the real helper, and restore the caller. x30 necessarily holds the
# link for BL; x19 holds SP for snapshots and remains part of the comparison.
lines = ['.text', '.global test_pause_state', '.p2align 2', 'test_pause_state:',
         'sub sp, sp, #1024']
for i in range(0, 30, 2):
    lines += [f'stp x{i}, x{i+1}, [sp, #{i*8}]']
lines += ['str x30, [sp, #240]']
for i in range(32):
    lines += [f'str q{i}, [sp, #{256+i*16}]']
lines += ['mrs x0, nzcv', 'mrs x1, fpcr', 'mrs x2, fpsr', 'str x0, [sp, #768]', 'str x1, [sp, #776]', 'str x2, [sp, #784]',
          'sub sp, sp, #2048']
for i in range(30):
    lines += [f'mov x{i}, #{i+123}']
for i in range(32):
    lines += [f'movi v{i}.16b, #{i+77}']
lines += ['mov x30, #0xa0000000', 'msr nzcv, x30', 'mov x30, #0x400000', 'msr fpcr, x30',
          'mov x30, #0x10', 'msr fpsr, x30']
for offset in (0, 1024):
    if offset:
        lines += ['bl _recomp_spin_pause']
    for i in range(0, 30, 2):
        # STP integer offset limited to 504; SIMD to 1008. Use an SP-derived
        # base after preserving x30, which isn't a guest architectural register.
        lines += [f'add x30, sp, #{offset}', f'stp x{i}, x{i+1}, [x30, #{i*8}]']
    for i in range(32):
        lines += [f'add x30, sp, #{offset+256+i*16}', f'str q{i}, [x30]']
    lines += ['mrs x30, nzcv', f'str x30, [sp, #{offset+768}]',
              'mrs x30, fpcr', f'str x30, [sp, #{offset+776}]',
              'mrs x30, fpsr', f'str x30, [sp, #{offset+784}]']
lines += ['mov x0, #0', 'mov x1, #0', 'add x2, sp, #1024', '1:',
          'ldr x3, [sp, x1]', 'ldr x4, [x2, x1]', 'cmp x3, x4', 'b.ne 2f',
          'add x1, x1, #8', 'cmp x1, #240', 'b.eq 3f', 'cmp x1, #792', 'b.lo 1b', 'b 4f',
          '3:', 'mov x1, #256', 'b 1b', '2:', 'mov x0, #1', '4:',
          'add sp, sp, #2048', 'str x0, [sp, #800]',
          'ldr x0, [sp, #768]', 'ldr x1, [sp, #776]', 'ldr x2, [sp, #784]',
          'msr nzcv, x0', 'msr fpcr, x1', 'msr fpsr, x2']
for i in range(32):
    lines += [f'ldr q{i}, [sp, #{256+i*16}]']
for i in range(2, 30, 2):
    lines += [f'ldp x{i}, x{i+1}, [sp, #{i*8}]']
lines += ['ldr x1, [sp, #8]', 'ldr x30, [sp, #240]', 'ldr x0, [sp, #800]',
          'add sp, sp, #1024', 'ret']
(build / 'pause-state.S').write_text('\n'.join(lines) + '\n')
