"""Run immutable-source bridge bank; optional E4 object directory replaces three runtime units."""
from pathlib import Path
import subprocess,sys,tarfile,io,json,hashlib,fcntl
canonical=Path('/mnt/v/masseffect/me1-sw2');tmp=Path('/tmp/me1-build/t2013');tmp.mkdir(parents=True,exist_ok=True)
out=canonical/'out/t2013-fast-bridge';out.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
commit=sys.argv[1];objdir=Path(sys.argv[2]) if len(sys.argv)>2 else None
snap=tmp/commit[:8];snap.mkdir(exist_ok=True)
a=subprocess.check_output(['git','--git-dir='+str(canonical/'.git'),'archive',commit,'runtime'])
with tarfile.open(fileobj=io.BytesIO(a)) as t:t.extractall(snap,filter='data')
src=snap/'runtime/switch/source';incs=['-I'+str(p) for p in [src,snap/'runtime/bare',Path('/tmp/me1-build/t1958/final-src/runtime/bare'),Path('/home/icasula/e2-t1173-hle-indexed/out/codex-imports/final')]]
units=['lift_fast_libc','lift_heap','lift_heap_core','lift_sync','sw_trampoline'];files=[]
for n in units:
 p=objdir/(n+'.o') if objdir else src/(n+('.S' if n=='sw_trampoline' else '.c'))
 files.append(p)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-falign-functions=16','-pthread','-ffunction-sections','-fdata-sections',*incs,here/'bank.c',here/'registers.S',*files,'-Wl,--gc-sections','-o',tmp/'bank']
def run(n,c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=180);(out/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,(p.stdout+p.stderr)[-3000:]);print(n,'PASS',flush=True)
run('build',cmd)
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('qemu',['qemu-aarch64-static',tmp/'bank'])
# Reuse T1981 exhaustive byte deltas, caps, protected edges and UTF-16 cases.
if not objdir:
 test=snap/'runtime/switch/test/t1981_fast_libc.c'
 if test.exists():
  run('libc-build',['aarch64-linux-gnu-gcc','-static','-O2',*incs,test,src/'lift_fast_libc.c','-o',tmp/'libc'])
  with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX);run('libc-qemu',['qemu-aarch64-static',tmp/'libc'])
(out/'recipe.json').write_text(json.dumps({'commit':commit,'objects':str(objdir) if objdir else None,'inputs':[{ 'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files],'command':list(map(str,cmd)),'result':'PASS','limits':['Manual fast table: dispatch init/default activation must be validated separately.','Fallback observes real trampoline frame with fixture slow provider; not a full slow-shim equivalence proof.','No console performance claim.']},indent=2))
