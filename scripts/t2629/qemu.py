"""QEMU regression using real bridge/context/dispatch, with existing service fixtures."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('imports',type=Path);a=p.parse_args()
r=Path(__file__).resolve().parents[2];a.out.mkdir(parents=True,exist_ok=False)
def run(cmd,log,env=None):
 q=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log.write_text(q.stdout+q.stderr);assert q.returncode==0,str(log)
reports=[]
for mode in (0,1):
 env=dict(os.environ,LIFT_INLINE_BRIDGE_CONTEXT=str(mode))
 run([sys.executable,str(r/'tests/hle_reentry/run.py'),str(a.out/f'reentry-{mode}'),str(a.imports)],a.out/f'reentry-{mode}.log',env)
 env['HLE_REENTRY_PRODUCTION']='1'
 env['HLE_REENTRY_BRIDGE']=str(r/'runtime/switch/source/sw_trampoline.S')
 run([sys.executable,str(r/'tests/hle_reentry/run.py'),str(a.out/f'production-reentry-{mode}'),str(a.imports)],a.out/f'production-reentry-{mode}.log',env)
 # Reuse cache collision/quota/diagnostic guards; bind real context TLS instead of the old getter stub.
 c=(r/'tests/arm64/indirect/cache_contract.c').read_text().replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;', 'unsigned lift_fast_diag_block,recomp_sample_enabled;\n_Thread_local unsigned lift_quota_left=100,lift_preemptive_mode;')
 c+='\nvoid pf_activate(void*p,uint64_t t){(void)p;(void)t;}\nvoid pf_reset(void*p){(void)p;}\n'
 (a.out/'cache.c').write_text(c)
 asm=(r/'tests/arm64/indirect/cache_fixture.S').read_text();start=asm.index('.global _recomp_guest_context_v2');end=asm.index('.global cache_target');asm=asm[:start]+asm[end:];(a.out/'cache.S').write_text(asm)
 for stats in (0,1):
  exe=a.out/f'cache-{mode}-{stats}'
  cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2',f'-DLIFT_INLINE_BRIDGE_CONTEXT={mode}','-DLIFT_INDIRECT_CACHE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/profiler')]
  if stats:cmd+=['-DLIFT_INDIRECT_STATS']
  cmd+=[str(a.out/'cache.c'),str(a.out/'cache.S'),str(r/'runtime/bare/dispatch_guest.S'),str(r/'runtime/bare/guest_context.S'),str(r/'runtime/bare/guest_context.c'),'-o',str(exe)]
  run(cmd,a.out/f'cache-{mode}-{stats}-build.log');run(['qemu-aarch64-static','-cpu','max',str(exe)],a.out/f'cache-{mode}-{stats}.log')
  reports.append(dict(mode=mode,stats=stats,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
(a.out/'results.json').write_text(json.dumps(dict(status='PASS',cache=reports,reentry_modes=[0,1],production_reentry_modes=[0,1],limits=['Service bodies and profiler hooks use fixtures; real bridge, getter, dispatcher and quota/depth bodies compiled.','Production guard disabled: assert inherited F4 scratch outputs x2=0, x16=entry NZCV; all other snapshot outputs use the existing strict contract.','Cache exercises hit, collision, quota exhaustion and diagnostics fallback; no physical performance measurement.']),indent=2)+'\n')
print('QEMU PASS: OFF/ON reentry + two negative controls each; four cache contracts')
