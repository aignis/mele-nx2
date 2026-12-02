from pathlib import Path
import json,shutil,hashlib,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hit-prologue';O.mkdir(exist_ok=True)
parent=R/'out/night-20261201/packed-cache-asm/candidate.S'
s=parent.read_text();head='''#ifndef LIFT_INDIRECT_HIT_PROLOGUE
#define LIFT_INDIRECT_HIT_PROLOGUE 0
#endif
#if LIFT_INDIRECT_HIT_PROLOGUE && LIFT_INDIRECT_PACKED_CACHE && !defined(LIFT_INDIRECT_STATS)
#define LIFT_INDIRECT_HIT_PROLOGUE_ACTIVE 1
#else
#define LIFT_INDIRECT_HIT_PROLOGUE_ACTIVE 0
#endif
'''
# Admission evaluated after existing PACKED default definition.
pos=s.index('#include "guest_context_asm.h"');s=s[:pos]+head+s[pos:]
s=s.replace('    stp x1,x2,[sp,#-32]!\n    stp x3,x17,[sp,#16]', '''#if LIFT_INDIRECT_HIT_PROLOGUE_ACTIVE
    stp x1,x2,[sp,#-16]!
#else
    stp x1,x2,[sp,#-32]!
    stp x3,x17,[sp,#16]
#endif''',1)
a=s.index('    eor x17,x0,x0,lsr #12');b=s.index('    /* lift_quota_left',a)
old=s[a:b]
new='''    eor x16,x0,x0,lsr #12
    and x16,x16,#4095
    adrp x1,recomp_indirect_packed_cache
    add x1,x1,:lo12:recomp_indirect_packed_cache
    ldr x2,[x1,x16,lsl #3]
    mov w16,w2
    eor x16,x16,x0
    cbnz x16,.Lcache_miss\\@
    lsr x16,x2,#32
    cbz x16,.Lcache_miss\\@
    adrp x1,_start
    add x1,x1,:lo12:_start
    add x16,x1,x16
'''
s=s[:a]+'#if LIFT_INDIRECT_HIT_PROLOGUE_ACTIVE\n'+new+'#else\n'+old+'#endif\n'+s[b:]
restore='    ldp x3,x17,[sp,#16]\n    ldp x1,x2,[sp],#32'
assert s.count(restore)==2
s=s.replace(restore,'''#if LIFT_INDIRECT_HIT_PROLOGUE_ACTIVE
    ldp x1,x2,[sp],#16
#else
'''+restore+'\n#endif')
(O/'candidate.S').write_text(s);shutil.copy2(parent.parent/'guest_context_asm.h',O/'guest_context_asm.h')
recipe={'task':'T1865','interface':'indirect-hit-prologue-compose-v1','status':'HEADER_PREPARING_ISOLATED_PILOT','objects_ready':False,'global_pass':False,'parent':'out/night-20261201/I06-packed-cache/verification.json','parent_source':'out/night-20261201/packed-cache-asm/candidate.S','parent_source_sha256':hashlib.sha256(parent.read_bytes()).hexdigest(),'activation':'LIFT_INDIRECT_HIT_PROLOGUE default0; active only packed=1 and STATS undefined; otherwise exact parent path','allowed_substitution':'bare_dispatch_guest.o only, NOT COMPOSED','scope':'isolated objects and real ABI banks; no link/NRO/FTP/I06 edits','utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
print('HEADER',str(O/'compose-recipe.json'))
