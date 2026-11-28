"""Run existing cache fixture and actual-dispatch route/concurrency tests.
Usage: python3 tests/arm64/indirect/acceptance/run.py --out /tmp/unique-run
No implementation is accepted by this harness; source hashes identify observations.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path)
a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
root=Path(__file__).resolve().parents[4];bank=root/'tests/arm64/indirect';here=Path(__file__).resolve().parent
reports=[]
def run(name,sources,flags):
 exe=a.out/name
 cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-I'+str(root/'runtime/bare'),*flags,*map(str,sources),str(root/'runtime/bare/dispatch_guest.S'),'-o',str(exe)]
 build=subprocess.run(cmd,capture_output=True,text=True);(a.out/(name+'.build.log')).write_text(build.stdout+build.stderr)
 if build.returncode:raise RuntimeError('build failed: '+name)
 r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=60)
 (a.out/(name+'.log')).write_text(r.stdout+r.stderr)
 reports.append(dict(case=name,rc=r.returncode,command=cmd));print(name,r.returncode,r.stdout.strip(),flush=True)
 if r.returncode:raise RuntimeError('execution failed: '+name)
# Reuse existing full-register cache checks, adapting only fixture quota to current TLS ABI.
c=(bank/'cache_contract.c').read_text().replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;','__thread unsigned lift_quota_left=100;\nunsigned lift_fast_diag_block,recomp_sample_enabled;')
(a.out/'cache.c').write_text(c)
try:
 for stats in (False,True):
  flags=['-DLIFT_INDIRECT_CACHE']+(['-DLIFT_INDIRECT_STATS'] if stats else [])
  run('cache-'+str(int(stats)),[a.out/'cache.c',bank/'cache_fixture.S'],flags)
 for cache in (False,True):
  run('routes-'+str(int(cache)),[here/'routes.c',here/'routes.S',root/'runtime/bare/guest_context.S'],['-DLIFT_INDIRECT_CACHE'] if cache else [])
finally:
 hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'runtime/bare/dispatch_guest.S',root/'runtime/bare/guest_context.S',bank/'cache_contract.c',bank/'cache_fixture.S',here/'routes.c',here/'routes.S']}
 (a.out/'result.json').write_text(json.dumps(dict(observations=reports,source_hashes=hashes,implementation_accepted=False),indent=2)+'\n')
