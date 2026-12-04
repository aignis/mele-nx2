"""Build only committed sources; directed C++ reentry bank, no emitter/ARM corpus."""
from pathlib import Path
import argparse, subprocess, json, hashlib, tarfile, io, time, fcntl
PIN='3aaddf5876ceebf51df19b8449948d7ec2847fca'
REF='f2197141720469ad3fc16bffb274e3daa0db806d'
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 git=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
 def blob(pin,path):return subprocess.check_output([*git,'show',pin+':'+path])
 out=a.out;out.mkdir(parents=True,exist_ok=False)
 source=out/'source';source.mkdir()
 paths=['runtime/cpp','tests/t2891','runtime/bare/hle_call.h','runtime/bare/libm_shims.c','runtime/switch/source/lift_hle_route.h','runtime/switch/source/lift_sync.h','runtime/switch/source/lift_service_owner.h','runtime/switch/source/lift_wait_graph.h']
 archive=subprocess.check_output([*git,'archive',a.commit,*paths])
 with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(source,filter='data')
 context_path='tests/t2548/historical/pkg/runtime/core/recomp_context.h'
 (source/'recomp_context.h').write_bytes(blob(PIN,context_path))
 provenance=[]
 for p in sorted(source.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(source).as_posix();pin,path=(PIN,context_path) if rel=='recomp_context.h' else (a.commit,rel)
  expected=hashlib.sha256(blob(pin,path)).hexdigest();assert sha(p)==expected
  provenance.append(dict(path=rel,commit=pin,blob_path=path,source_sha256=sha(p),blob_sha256=expected))
 build=Path('/tmp/me1-build/t2891')/out.name;build.mkdir(parents=True,exist_ok=False)
 cc='/usr/lib/llvm-19/bin/clang';cxx=cc+'++'
 common=['--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-O2','-march=armv8-a','-ffunction-sections','-fdata-sections','-I'+str(source),'-I'+str(source/'runtime/bare'),'-I'+str(source/'runtime/cpp')]
 commands=[]
 def command(cmd,name):
  commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);(out/name).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
 command([cc,*common,'-c',str(source/'runtime/bare/libm_shims.c'),'-o',str(build/'libm.o')],'libm-build.log')
 binary=out/'qemu.elf'
 command([cxx,*common,'-std=c++17','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-static',str(source/'runtime/cpp/hle_reentry.cpp'),str(source/'tests/t2891/bank.cpp'),str(build/'libm.o'),'-Wl,--gc-sections','-lm','-o',str(binary)],'cpp-build.log')
 compare_scope={'__name__':'t2880_compare'}
 comparator=blob(REF,'tests/t2880/run.py');(out/'reference-comparator.py').write_bytes(comparator)
 exec(compile(comparator,'t2880/run.py','exec'),compare_scope)
 reference=out/'reference.jsonl';reference.write_bytes(blob(REF,'tests/t2880/evidence/t2592-trace.jsonl'))
 runs=[]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,arg in [('positive',None),('negative-missing','missing'),('negative-stack','stack'),('negative-quota','quota')]:
   cmd=['qemu-aarch64-static','-cpu','max',str(binary)]+([arg] if arg else [])
   start=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
   (out/(name+'.log')).write_text(p.stdout+p.stderr)
   runs.append(dict(name=name,command=cmd,returncode=p.returncode,seconds=time.monotonic()-start))
   if arg:assert p.returncode!=0 and 'CPP_REENTRY_REJECT' in p.stderr,(name,p.stderr)
   else:
    assert p.returncode==0,(p.stdout,p.stderr)
    rows=[json.loads(line[6:]) for line in p.stdout.splitlines() if line.startswith('TRACE ')]
    trace=out/'cpp-trace.jsonl';trace.write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
    result=compare_scope['compare'](reference,trace)
    (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    assert result=={'status':'MATCH','events':16},result
 for r in provenance:assert sha(source/r['path'])==r['source_sha256']
 receipt=dict(task='T2891',status='PASS_DIRECTED_CPP_REENTRY',commit=a.commit,context_commit=PIN,reference_commit=REF,comparison=result,sources=provenance,commands=commands,runs=runs,binary_sha256=sha(binary),trace_sha256=sha(out/'cpp-trace.jsonl'),limits=['Directed C++ guest fixture mirroring T2880, not emitted game corpus or Switch runtime integration.','Test outer/inner HLE providers perform actual synchronous C++ callback execution; leaf uses existing production libm_shims.','FS is a transported pattern, not dereferenced TLS; no real fiber/thread switch.','Observer is an integration hook; production video capture/invalidation hooks are not yet wired. Slot8 carries guest return PC, not legacy ARM host LR.','No ARM fallback, emitter modifications or T2887 changes.'],attribution=['GuestContext from PS4Recomp historical snapshot GPL-2.0-or-later; existing HLE frame/math code reused from project. New cooperative adapter GPL-3.0-or-later.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],comparison=result,runs=runs)))
if __name__=='__main__':main()

