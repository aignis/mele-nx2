from pathlib import Path
import tempfile
from audit import audit
cases={
 'prefix_rbp':('''_fn_0x80:
 // 0x80: MOV RBP, RSP
 mov x25, x26
 // 0x83: Prefix(0xc4) Prefix(0xe2) LOCK ANDN RBP, RCX, RBX
 and x25, x21, x20
 // 0x88: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''',1),
 'frame':('''_fn_0x10:
 // 0x10: MOV RBP, RSP
 mov x25, x26
 // 0x13: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''',0),
 'data_rmw':('''_fn_0x20:
 // 0x20: MOV RBP, RDI
 mov x25, x24
 // 0x23: INC [RBP]
 ldr x16, [x28, x25]
 add x16, x16, #1
 str x16, [x28, x25]
''',2),
 'already_ordered':('''_fn_0x30:
 // 0x30: MOV RAX, [RBP]
 ldr x19, [x28, x25]
 dmb ishld
''',0),
 'conditional_frame':('''_fn_0x40:
 // 0x40: JE .+10
 b.eq L_fn_0x40_loc_0x50
 // 0x42: MOV RBP, RSP
 mov x25, x26
 // 0x45: JMP .+10
 b L_fn_0x40_loc_0x50
L_fn_0x40_loc_0x50:
 // 0x50: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''',1),
 'recovered_indirect':('''_fn_0x60:
 // 0x60: MOV RBP, RSP
 mov x25, x26
 // 0x63: JMP RAX
 cbz x16, L_fn_0x60_loc_0x70
 b _recomp_indirect_jump
L_fn_0x60_loc_0x70:
 // 0x70: MOV RAX, [RBP]
 ldr x19, [x28, x25]
''',0),
}
with tempfile.TemporaryDirectory() as d:
 for name,(text,n) in cases.items():
  p=Path(d)/(name+'.s');p.write_text(text);r=audit(p,True);assert r['counts'].get('unordered_arm_sites',0)==n,(name,r)
  print(name,'PASS')
