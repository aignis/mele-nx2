# Real70 cache bridge with ABI3 slow return refresh and adversarial FP/x18 clobber.
from pathlib import Path
import subprocess,json
r=Path(__file__).resolve().parents[2];out=r/'out/t823/final/indirect';out.mkdir(parents=True,exist_ok=True)
s=(r/'tests/arm64/indirect/cache_contract.c').read_text()
s='#include "guest_context.h"\n'+s
s=s.replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;', '_Thread_local unsigned lift_quota_left=100;unsigned lift_fast_diag_block,recomp_sample_enabled;\nstatic _Thread_local LiftGuestContext rebound;')
s=s.replace('lookups++;if(rip', 'lookups++;lift_guest_context_activate(&rebound);__asm__ volatile("mov x18,#0xdead\\nmsr fpcr,xzr\\nmsr fpsr,xzr":::"x18");if(rip')
s=s.replace('if(i!=16)', 'if(i!=16 && i!=18)')
s=s.replace(' assert(captured.x[16]', ' assert(captured.x[18]==(uintptr_t)lift_guest_context_current());\n assert(captured.x[16]')
(out/'contract.c').write_text(s)
s=(r/'tests/arm64/indirect/cache_fixture.S').read_text();start=s.index('.global _recomp_guest_context_v2');end=s.index('.global cache_target');s=s[:start]+s[end:]
s=s.replace(' mov x18,#1818', ' stp x16,x30,[sp,#-16]!\n bl _recomp_guest_context_v2\n mov x18,x16\n ldp x16,x30,[sp],#16')
(out/'fixture.S').write_text(s)
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_INDIRECT_CACHE','-DLIFT_CONTEXT_POISON','-DLIFT_CONTEXT_ASSERT','-I'+str(r/'runtime/bare'),str(out/'contract.c'),str(out/'fixture.S')]+[str(r/x) for x in ['runtime/bare/dispatch_guest.S','runtime/bare/guest_context.S','runtime/bare/guest_context.c']]+['-o',str(out/'probe')]
x=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/'probe')],capture_output=True,text=True,timeout=30);(out/'run.log').write_text(x.stdout+x.stderr);print(x.returncode,x.stdout,x.stderr);assert x.returncode==0
(out/'results.json').write_text(json.dumps(dict(rc=x.returncode,stdout=x.stdout,command=cmd),indent=2))
