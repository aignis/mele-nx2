"""Deterministic ASM-only I02 packed payload; OFF keeps old instructions/barriers."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
R=Path('/mnt/v/masseffect/me1-sw2') if Path('/mnt/v').exists() else Path('V:/masseffect/me1-sw2')
O=R/'out/night-20261201/packed-cache-asm';P=R/'out/night-20261201/quota-native'
s=(P/'bare_dispatch_guest.S').read_text();assert hashlib.sha256((P/'bare_dispatch_guest.S').read_bytes()).hexdigest()=='3d9f73e4d6d2ca0084198bf2f4fa36209811a22b1cda2fa83b940ce826bfa114'
head='''#ifndef LIFT_INDIRECT_PACKED_CACHE
#define LIFT_INDIRECT_PACKED_CACHE 0
#endif
#if LIFT_INDIRECT_PACKED_CACHE && !defined(LIFT_INDIRECT_CACHE)
#error packed cache requires existing cache infrastructure
#endif
'''
s=head+s
storage='''#if LIFT_INDIRECT_PACKED_CACHE
    .balign 64
    .global recomp_indirect_packed_cache
    .hidden recomp_indirect_packed_cache
    .type recomp_indirect_packed_cache, %object
recomp_indirect_packed_cache:
    .zero 32768
    .size recomp_indirect_packed_cache, .-recomp_indirect_packed_cache
    .hidden _start
#endif
'''
s=s.replace('#ifdef LIFT_INDIRECT_STATS\n',storage+'#ifdef LIFT_INDIRECT_STATS\n',1)
a=s.index('    adrp x1,recomp_indirect_cache',s.index('.macro CACHE_FAST'));b=s.index('    /* lift_quota_left',a)
fast='''    adrp x1,recomp_indirect_packed_cache
    add x1,x1,:lo12:recomp_indirect_packed_cache
    add x17,x1,x17,lsl #3
    ldr x2,[x17]
    mov w3,w2
    eor x3,x3,x0
    cbnz x3,.Lcache_miss\\@
    lsr x16,x2,#32
    cbz x16,.Lcache_miss\\@
    adrp x1,_start
    add x1,x1,:lo12:_start
    add x16,x1,x16
'''
s=s[:a]+'#if LIFT_INDIRECT_PACKED_CACHE\n'+fast+'#else\n'+s[a:b]+'#endif\n'+s[b:]
a=s.index('    cbz x16',s.index('.macro CACHE_STORE'));b=s.index('    .endm',a)
store='''    cbz x16,.Lpacked_skip\\@
    ldr x3,[sp,#16]
    lsr x5,x3,#32
    cbnz x5,.Lpacked_skip\\@
    and x5,x16,#3
    cbnz x5,.Lpacked_skip\\@
    adrp x4,_start
    add x4,x4,:lo12:_start
    sub x6,x16,x4
    cbz x6,.Lpacked_skip\\@
    lsr x5,x6,#32
    cbnz x5,.Lpacked_skip\\@
    orr x6,x3,x6,lsl #32
    eor x5,x3,x3,lsr #12
    and x5,x5,#4095
    adrp x4,recomp_indirect_packed_cache
    add x4,x4,:lo12:recomp_indirect_packed_cache
    add x4,x4,x5,lsl #3
    str x6,[x4]
.Lpacked_skip\\@:
'''
s=s[:a]+'#if LIFT_INDIRECT_PACKED_CACHE\n'+store+'#else\n'+s[a:b]+'#endif\n'+s[b:]
(O/'bare_dispatch_guest.S').write_text(s)
(H/'candidate.S').write_text(s)
(H/'guest_context_asm.h').write_bytes((P/'guest_context_asm.h').read_bytes())
# Fix outdated research contract, with explicit change record; retain historical bounds.
f=R/'out/night-20261201/indirect-packed-cache-recipe.json';j=json.loads(f.read_text('utf-8-sig'))
if j.get('pilot_base_correction',{}).get('task')!='T1841':
 j['pilot_base_correction']=dict(task='T1841',parent='out/night-20261201/I02-quota-native/verification.json',previous='exact133',reason='User #772; retain I02 native quota correction; no new HLE/hash/counter delta',historical_evidence='133 evidence remains historical; use bounds-I02 and final candidate recertification')
 j['conclusion']=j['conclusion'].replace('on exact133','on exact I02 with native quota correction')
 j['one_design']['future_switch']='LIFT_INDIRECT_PACKED_CACHE=0 by default; exact I02, only bare_dispatch_guest.o changes, retain545 inputs including quota correction and existing lookup counter; no HLE changes.'
 j['preserved_behavior']['quota']='Exact I02 native bypass and cooperative quota block unchanged; no skip/double decrement on accepted hit; rejected payload follows existing slow path.'
 j['preserved_behavior']['diagnostic']=j['preserved_behavior']['diagnostic'].replace('exact133','I02')
 f.write_text(json.dumps(j,indent=2)+'\n')
print('GENERATED',hashlib.sha256(s.encode()).hexdigest())
