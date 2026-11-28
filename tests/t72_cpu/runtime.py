"""Rebuild ABI-dependent runtime and all eight assembly boundaries in one source tree."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,argparse
a=argparse.ArgumentParser();a.add_argument("--hle-policy",required=True,choices=["base72","veto80b"]);policy=a.parse_args().hle_policy
r=Path(__file__).resolve().parents[2];out=r/'out/t72_cpu/final';b=out/'runtime/build-runtime-lift-gfx';b.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-t72-all-in-one')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs={}
for folder in ['out/lift-gen','out/codex-imports/final','out/pd3-gen']:
 for p in (base/folder).glob('*'):
  if not p.is_file() or p.suffix not in ['.c','.h','.S','.inc']:continue
  q=r/folder/p.name;q.parent.mkdir(parents=True,exist_ok=True)
  if not q.exists():shutil.copyfile(p,q)
  assert sha(p)==sha(q);inputs[str(p)]=sha(p)
targets=['sw_trampoline.o','bare_dispatch_guest.o','bare_guest_call.o','sw_threads_asm.o','bare_bink_yield.o','bare_oodle_hle.o','lift_spin_yield.o','guest_context_asm.o','guest_context.o','lift_threads.o','sw_libc_shims.o','sw_libm_shims.o','lift_dispatch.o','lift_videoout.o','dispatch_gen.o','lift_fixed720_probe.o']
env=dict(os.environ,DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
cmd=['make','-B','-j4','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+':'.join(map(str,[r/'runtime/switch/source',r/'runtime/bare',r/'out/lift-gen'])),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_AUDIO=1','ME1_NATIVE_2CORE=1','NORING=1','HEAP=1','T73_SIX_CORE=1','RUNTIME_DISPATCH_FLAGS='+('-ULIFT_NOLOG -ULIFT_TRACE_RING -DLIFT_TRACE_RING=1 -DME1_HOST_IMPORT_BUFFERS=1 -UME1_FAST_HLE -DME1_FAST_HLE=0' if policy=='veto80b' else ''),'RUNTIME_RECIPE_FLAGS=-MD -DLIFT_CONTEXT_ASSERT -DLIFT_RECIPE_HEAP=$(HEAP) -include '+str(r/'runtime/bare/guest_context_abi.h'),'INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE','INDIRECT_STATS_FLAGS=',*targets]
cmd.insert(-len(targets),'CC='+str(r/'tests/t72_cpu/compiler.py'))
env['LIFT_HLE_POLICY']=policy
# DEFINES is inherited from exact72, with no assignment in the make argv.
env['DEFINES']='-MD -DLIFT_NOLOG -DME1_FAST_HLE=1'
env['LIFT_RECIPE_AUDIT']=str(out/'compiler-audit')
(out/'runtime-command.json').write_text(json.dumps(cmd,indent=2))
dry=subprocess.run(cmd[:1]+['-n']+cmd[1:],env=env,capture_output=True,text=True)
assert dry.returncode==0,dry.stderr
(out/'runtime-preflight.json').write_text(json.dumps(dict(policy=policy,base72_DEFINES=env['DEFINES'],DEFINES_overwritten=False,command=cmd,dry_run=dry.stdout,differences=['ABI3 forced header','context assertions','indirect immutable row cache; stats off','dispatcher veto80b only if explicitly selected']),indent=2))
print('PREFLIGHT_RECORDED',policy,flush=True)
with (out/'runtime-build.log').open('w') as log:x=subprocess.run(cmd,env=env,stdout=log,stderr=log)
assert x.returncode==0,str(out/'runtime-build.log')
rows=[]
for name in targets:
 p=b/name;dep=p.with_suffix('.d');assert dep.exists();s=dep.read_text()
 for token in s.replace('\\\n',' ').split():
  if token.startswith('/home/icasula/') and Path(token).is_file():assert token.startswith(str(r)+'/'),token
 rows.append(dict(name=name,object=str(p),sha256=sha(p),depfile=str(dep),depfile_sha256=sha(dep)))
for p,h in inputs.items():assert sha(Path(p))==h
(out/'runtime.json').write_text(json.dumps(dict(objects=rows,generated_inputs=inputs,command=cmd),indent=2))
print('RUNTIME_PASS',len(rows),flush=True)
