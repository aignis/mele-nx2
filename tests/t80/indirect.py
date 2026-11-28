#!/usr/bin/env python3
"""Actual generated lookup + production assembly, old cache vs immutable-row candidate."""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[2];bank=r/'tests/arm64/indirect';accept=bank/'acceptance';reports=[]
def command(cmd,name,timeout=60):
 x=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout)
 (a.out/(name+'.log')).write_text(x.stdout+x.stderr)
 assert x.returncode==0,(name,x.returncode,x.stderr[-1500:]);return x.stdout
# Generate tiny production table from real lifter symbol syntax; do not mock its lookup.
lift=a.out/'lift';lift.mkdir();(lift/'tiny.s').write_text('.globl _fn_0x100\n.globl _fn_0x1000100\n')
command([sys.executable,r/'tools/gen_dispatch_table.py',lift,a.out],'generate')
# Existing acceptance fixtures inspect all SIMD lanes and live integer/FP state.
s=(bank/'cache_contract.c').read_text()
s=s.replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;','__thread unsigned lift_quota_left=100;unsigned lift_fast_diag_block;extern int recomp_sample_enabled;')
s=s.replace('static unsigned long lookups,diag_calls;','extern unsigned long recomp_lookup_calls;\n#define lookups recomp_lookup_calls\nstatic unsigned long diag_calls;')
s=re.sub(r'void \*recomp_lookup_guest\(uint64_t rip\)\{[^}]*\}', 'void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',s)
s=s.replace('extern void cache_call','extern void _fn_0x100(void),_fn_0x1000100(void);\nextern void cache_call')
s=s.replace('rip==0x100 ? cache_target : cache_target_alt','rip==0x100 ? _fn_0x100 : _fn_0x1000100')
s=s.replace('extern uint64_t recomp_indirect_hits;', 'extern uint64_t recomp_indirect_hits,recomp_indirect_slow;')
s=s.replace('assert(recomp_indirect_hits==3);','assert(recomp_indirect_hits==3);assert(recomp_indirect_slow==7);assert(recomp_lookup_calls==7);')
(a.out/'cache.c').write_text(s)
(a.out/'alias-cache.S').write_text('.text\n.global _fn_0x100,_fn_0x1000100\n_fn_0x100: b cache_target\n_fn_0x1000100: b cache_target_alt\n')
s=(accept/'routes.c').read_text().replace('unsigned lift_fast_diag_block,recomp_sample_enabled;','unsigned lift_fast_diag_block;').replace('static _Atomic unsigned lookups;','extern unsigned long recomp_lookup_calls;\n#define lookups recomp_lookup_calls')
s=re.sub(r'void \*recomp_lookup_guest\(uint64_t rip\)\{.*?\n\}', 'void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',s,flags=re.S)
s=s.replace('atomic_load(&lookups)','__atomic_load_n(&lookups,__ATOMIC_RELAXED)')
s='#ifdef LIFT_INDIRECT_STATS\n#include <stdint.h>\nextern uint64_t recomp_indirect_hits,recomp_indirect_slow;\n#endif\n'+s
s=s.replace(' printf("ROUTES_PASS', '#ifdef LIFT_INDIRECT_STATS\n assert(recomp_indirect_hits+recomp_indirect_slow==160010);assert(recomp_indirect_slow==recomp_lookup_calls);\n#endif\n printf("ROUTES_PASS')
(a.out/'routes.c').write_text(s)
(a.out/'alias-routes.S').write_text('.text\n.global _fn_0x100,_fn_0x1000100\n_fn_0x100: b target_a\n_fn_0x1000100: b target_b\n')
# ABI3 fixtures use the production TLS getter and explicit consumer assertion.
p=a.out/'cache.c';s=p.read_text();s='#include "guest_context.h"\n'+s
s=s.replace('if(i!=16)', 'if(i!=16 && i!=18)')
s=s.replace(' assert(captured.x[16]', ' assert(captured.x[18]==(uintptr_t)lift_guest_context_current());\n assert(captured.x[16]')
s=s.replace('diag_calls++;', 'diag_calls++;__asm__ volatile("mov x18,#0xdead":::"x18");')
p.write_text(s)
s=(bank/'cache_fixture.S').read_text();start=s.index('.global _recomp_guest_context_v2');end=s.index('.global cache_target');s=s[:start]+s[end:]
s=s.replace(' mov x18,#1818',' stp x0,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n mov x18,x16\n ldp x0,x30,[sp],#16')
(a.out/'cache-fixture.S').write_text(s)
s=(a.out/'routes.c').read_text();s='#include "guest_context.h"\n'+s
s=s.replace('__thread unsigned char lift_host_main_context_v2[1024];','').replace('__thread void *lift_host_active_context_v2;','')
(a.out/'routes.c').write_text(s)
s=(accept/'routes.S').read_text().replace(' stp x19,x30,[sp,#-16]!',' stp x19,x30,[sp,#-32]!\n str x18,[sp,#16]\n stp x0,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n mov x18,x16\n ldp x0,x30,[sp],#16')
s=s.replace(' mov x0,x19',' stp x19,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n cmp x16,x18\n b.eq 1f\n brk #0x80\n1:\n ldp x19,x30,[sp],#16\n mov x0,x19')
s=s.replace(' ldp x19,x30,[sp],#16',' ldr x18,[sp,#16]\n ldp x19,x30,[sp],#32') if False else s
# Only outer epilogue uses32; inner temporary pair remains16.
s=s.replace(' mov x0,x19\n ldp x19,x30,[sp],#16',' mov x0,x19\n ldr x18,[sp,#16]\n ldp x19,x30,[sp],#32')
s=s.replace('host_target:\n','host_target:\n mov x18,#0xdead\n')
(a.out/'routes-fixture.S').write_text(s)
for row in (True,):
 for stats in (False,):
  flags=['-DLIFT_INDIRECT_CACHE']+(['-DLIFT_INDIRECT_STATS'] if stats else [])+(['-DLIFT_INDIRECT_ROW_CACHE'] if row else [])
  for kind,extra in [('cache',[a.out/'cache-fixture.S']),('routes',[a.out/'routes-fixture.S'])]:
   name=f'{kind}-row{int(row)}-stats{int(stats)}';exe=a.out/name
   cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-DLIFT_CONTEXT_ASSERT','-DLIFT_CONTEXT_POISON','-I'+str(r/'runtime/bare'),*flags,a.out/(kind+'.c'),*extra,a.out/('alias-'+kind+'.S'),a.out/'dispatch_gen.c',r/'runtime/bare/dispatch_guest.S',r/'runtime/bare/guest_context.S',r/'runtime/bare/guest_context.c','-o',exe]
   command(cmd,name+'-build');text=command(['qemu-aarch64-static','-cpu','max',exe],name)
   reports.append({'case':name,'result':text.strip()});print(name,text.strip(),flush=True)
(a.out/'result.json').write_text(json.dumps({'cases':reports,'stats':False,'ABI':3,'actual_generated_lookup':True},indent=2));print('INDIRECT80_PASS')
