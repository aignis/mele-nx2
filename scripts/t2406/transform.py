"""Insert ABI-preserving observer calls at actual guest instruction sites."""
import re

def hook(event,pc,reg='xzr'):
 # Save every GPR, all SIMD registers, NZCV, FPCR, FPSR, and maintain SP alignment.
 s=['    // T2406 observer begin','    sub sp, sp, #800']
 s += [f'    stp x{i}, x{i+1}, [sp, #{i*8}]' for i in range(0,30,2)]
 s += ['    str x30, [sp, #240]']
 s += [f'    stp q{i}, q{i+1}, [sp, #{256+i*16}]' for i in range(0,32,2)]
 for name,off in [('nzcv',768),('fpcr',776),('fpsr',784)]:s += [f'    mrs x16, {name}',f'    str x16, [sp, #{off}]']
 s += ['    mov x0, x28',f'    mov x1, #{event}',f'    movz x2, #{pc&65535}',f'    movk x2, #{pc>>16}, lsl #16']
 s += ['    mov x3, xzr' if reg=='xzr' else f'    ldr x3, [sp, #{int(reg[1:])*8}]']
 s += ['    ldr x4, [sp, #96]' if event in (4,5) else '    mov x4, xzr', '    bl me1_ring_witness']
 for name,off in [('nzcv',768),('fpcr',776),('fpsr',784)]:s += [f'    ldr x16, [sp, #{off}]',f'    msr {name}, x16']
 s += [f'    ldp q{i}, q{i+1}, [sp, #{256+i*16}]' for i in range(0,32,2)]
 s += ['    ldr x30, [sp, #240]']
 s += [f'    ldp x{i}, x{i+1}, [sp, #{i*8}]' for i in range(0,30,2)]
 return '\n'.join(s+['    add sp, sp, #800','    // T2406 observer end'])+'\n'

def transform(text):
 parts=re.split(r'(?=    // 0x[0-9a-f]+:)',text);sites=[];out=[parts[0]]
 for block in parts[1:]:
  m=re.match(r'    // 0x([0-9a-f]+): ([^\n]+)',block);pc=int(m[1],16);event=None;reg='xzr'
  # Exclude allocator initialization; it does not reserve/publish a command.
  if 'movk x16, #0x274, lsl #16' in block:
   if 'movz x16, #0x77b0, lsl #0' in block and 'str w17, [x28, x16]' in block:
    if 'mov w17, #0x1\n' in block:event=1
    elif 'mov w17, #0x0\n' in block and pc!=0x8f6ad8:event=3
   if 'movz x16, #0x77a8, lsl #0' in block:
    st=re.search(r'    str (x\d+), \[x28, x16\]',block)
    if st and not 0x8f6a00<=pc<0x8f6b00:event=2;reg=st[1]
   if 'movz x16, #0x77b8, lsl #0' in block:
    st=re.search(r'    str (x\d+), \[x28, x16\]',block)
    if st and not 0x8f6a00<=pc<0x8f6b00:event=5;reg=st[1]
  if pc==0x8fd777:event=4;reg='x19'
  if pc in (0x8fd732,0x8fd830,0x8fd8bc,0x8fd930,0x8fd9c4):event=5;reg='x21'
  if event:
   # For publication/reset the value may be computed inside the lowering: hook
   # immediately before its final store, after address/value materialization.
   if event in (2,5):
    point=block.index(f'    str {reg}, [x28, x16]')
   else:point=block.index('\n')+1
   block=block[:point]+hook(event,pc,reg)+block[point:]
   sites.append(dict(pc=hex(pc),event=event,value_register=reg))
  out.append(block)
 return ''.join(out),sites

if __name__=="__main__":
 import sys
 from pathlib import Path
 source=Path(sys.argv[1]);out=Path(sys.argv[2]);out.write_text(transform(source.read_text())[0])
