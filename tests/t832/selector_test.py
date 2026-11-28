from pathlib import Path
import json
from selector import accept,HELPER,PF,AF
valid='\n'.join(HELPER+(PF,AF))
assert accept(valid)
assert accept('\n'.join(HELPER+(PF,)))
mutations=[]
for a,b in [('x16','x17'),('x30','x29'),('x6','x7'),('_v2','_v3'),('#-16','#-32'),('#16','#32'),('mov x6, x16','mov x16, x6'),('strb w4','str w4'),('strb w5','strh w5'),('#0x9c','#0x9e'),('#0x9d','#0x9c'),('[x6, #0x9c]','[x6, #0x9c]!'),('[x6, #0x9c]','[x6], #0x9c'),('[x6, #0x9c]','[x6, x0]'),('[sp], #16','[sp, #16]')]:mutations.append(valid.replace(a,b))
for i in range(4):
 lines=valid.splitlines();del lines[i];mutations.append('\n'.join(lines))
lines=valid.splitlines();lines[0],lines[3]=lines[3],lines[0];mutations.append('\n'.join(lines))
for x in ('str x0, [sp]','add sp, sp, #16','sub sp, sp, #16','ldr x0, [x6, #0x9c]','strb w0, [x6, #0x9c]','strb w5, [x6, #0x9d]','bl _recomp_guest_context_v2','.inst 0xd503201f','.byte 1','.include "x.s"','.rept 2','.unknown x','L_label:','mov x0, x1; nop','unknown x0'):
 mutations.extend([x+'\n'+valid,valid+'\n'+x])
for i in range(1,4):
 lines=valid.splitlines();lines.insert(i,'mov x0, x1');mutations.append('\n'.join(lines))
for i,body in enumerate(mutations):assert not accept(body),i
r=Path(__file__).resolve().parents[2];(r/'out/t832/selector.json').write_text(json.dumps({'pass':True,'positive':2,'negatives':len(mutations)},indent=2))
print('SELECTOR PASS',len(mutations),'negatives')
