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
for row in (False,True):
 for stats in (False,True):
  flags=['-DLIFT_INDIRECT_CACHE']+(['-DLIFT_INDIRECT_STATS'] if stats else [])+(['-DLIFT_INDIRECT_ROW_CACHE'] if row else [])
  for kind,extra in [('cache',[bank/'cache_fixture.S']),('routes',[accept/'routes.S',r/'runtime/bare/guest_context.S'])]:
   name=f'{kind}-row{int(row)}-stats{int(stats)}';exe=a.out/name
   cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-I'+str(r/'runtime/bare'),*flags,a.out/(kind+'.c'),*extra,a.out/('alias-'+kind+'.S'),a.out/'dispatch_gen.c',r/'runtime/bare/dispatch_guest.S','-o',exe]
   command(cmd,name+'-build');text=command(['qemu-aarch64-static','-cpu','max',exe],name)
   reports.append({'case':name,'result':text.strip()});print(name,text.strip(),flush=True)
command(['gcc','-O2','-Wall','-Wextra','-Werror','-I'+str(r/'runtime/switch/source'),r/'tests/t793/window.c','-o',a.out/'window-host'],'window-host-build');command([a.out/'window-host'],'window-host')
command(['aarch64-linux-gnu-gcc','-static','-O2','-I'+str(r/'runtime/switch/source'),r/'tests/t793/window.c','-o',a.out/'window-arm'],'window-arm-build');command(['qemu-aarch64-static',a.out/'window-arm'],'window-arm')
# Verify actual SAMPLER integration (not just isolated formatting).
command(['gcc','-D_POSIX_C_SOURCE=200809L','-O2','-pthread','-I'+str(r/'runtime/switch/source'),r/'tests/t793/session.c',r/'runtime/switch/source/lift_session.c','-o',a.out/'session'],'session-build')
command([a.out/'session',a.out/'session.partial',a.out/'profile.log'],'session')
profile=(a.out/'profile.log').read_text();line=next(l for l in profile.splitlines() if 'tick=6000 SAMPLER' in l)
for token in ['cpu_main_ms=1000','cpu5_valid=1','cpu5_span_ms=5000','cpu5_frames=100','cpu5_hits=900','cpu5_slow=11','cpu5_lookup=14','cpu5_hle=4','cpu5_guest_us_per_frame=20000.000']:assert token in line,token
# Mixed cache layouts must fail at link, in both directions.
for asm_row,c_row in [(False,True),(True,False)]:
 tag=f'mixed-asm{int(asm_row)}-c{int(c_row)}'
 for name,source,row in [('asm',r/'runtime/bare/dispatch_guest.S',asm_row),('lookup',a.out/'dispatch_gen.c',c_row)]:
  flags=['-DLIFT_INDIRECT_CACHE']+(['-DLIFT_INDIRECT_ROW_CACHE'] if row else [])
  command(['aarch64-linux-gnu-gcc','-O2','-I'+str(r/'runtime/bare'),*flags,'-c',source,'-o',a.out/(tag+'-'+name+'.o')],tag+'-'+name)
 cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-I'+str(r/'runtime/bare'),a.out/'cache.c',bank/'cache_fixture.S',a.out/'alias-cache.S',a.out/(tag+'-asm.o'),a.out/(tag+'-lookup.o'),'-o',a.out/tag]
 x=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(a.out/(tag+'.log')).write_text(x.stdout+x.stderr)
 expected='recomp_indirect_row_cache' if c_row else 'recomp_lookup_guest_row'
 assert x.returncode!=0 and expected in x.stderr,(tag,x.stderr)
(a.out/'result.json').write_text(json.dumps({'cases':reports,'source_sha256':{str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [r/'runtime/bare/dispatch_guest.S',r/'tools/gen_dispatch_table.py',r/'runtime/switch/source/lift_cpu_window.h']},'physical_validation':False},indent=2)+'\n');print('T793_PASS')
