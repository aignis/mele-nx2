import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
"""Run immutable-source bridge bank; optional E4 object directory replaces three runtime units."""
from pathlib import Path
import subprocess,sys,tarfile,io,json,hashlib,fcntl
canonical=Path('/mnt/v/masseffect/me1-sw2');tmp=Path('/tmp/me1-build/t2020');tmp.mkdir(parents=True,exist_ok=True)
out=canonical/'out/t2020-real-dispatch';out.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
commit=sys.argv[1];objdir=Path(sys.argv[2]) if len(sys.argv)>2 else None
snap=tmp/commit[:8];snap.mkdir(exist_ok=True)
a=subprocess.check_output(['git','--git-dir='+str(canonical/'.git'),'archive',commit,'runtime'])
with tarfile.open(fileobj=io.BytesIO(a)) as t:t.extractall(snap,filter='data')
src=snap/'runtime/switch/source';incs=['-I'+str(p) for p in [src,snap/'runtime/switch/savedata',snap/'runtime/bare',Path('/tmp/me1-build/t1958/final-src/runtime/bare'),Path('/home/icasula/e2-t1173-hle-indexed/out/codex-imports/final')]]
shim=(src/'sw_libc_shims125.c').read_text().replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
(tmp/'shim.c').write_text('extern long host_sh_call(unsigned long,unsigned long*);\n'+shim)
units=['lift_dispatch','lift_fast_libc','lift_heap','lift_heap_core','lift_sync','lift_equeue','lift_videoout','sw_trampoline'];files=[tmp/'shim.c',snap/'runtime/bare/libm_shims.c']
for n in units:
 p=objdir/(n+'.o') if objdir else src/(n+('.S' if n=='sw_trampoline' else '.c'))
 files.append(p)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-falign-functions=16','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-ffunction-sections','-fdata-sections',*incs,here/'bank.c',here/'registers.S',*files,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-lm','-o',tmp/'bank']
def run(n,c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=180);(out/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==({'default-negative':77,'edge-known-fault':-11}.get(n,0)),(n,(p.stdout+p.stderr)[-3000:]);print(n,'PASS',flush=True)
run('build',cmd)
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);run('default-negative' if commit=='485416ac' else 'default',['qemu-aarch64-static',tmp/'bank']);run('legacy-control',['qemu-aarch64-static',tmp/'bank','--legacy']);run('edge-known-fault' if commit=='485416ac' else 'edge',['qemu-aarch64-static',tmp/'bank','--legacy','--edge'])

(out/'recipe.json').write_text(json.dumps({'commit':commit,'object_directory':str(objdir) if objdir else None,'command':list(map(str,cmd)),'result':'PASS_CONTROL_ONLY' if commit=='485416ac' else 'PASS_DEFAULT','transformations':['slow shim CNT register uses EL0 virtual counter on Linux','slow semihosting redirected to POSIX test adapter'],'limitations':['Linux compilation; final Switch objects not yet supplied','No T1981 repeat; production libc inputs unchanged','485416ac protected strlen sentinel fallback SIGSEGV: baseline known failure, must be fixed in candidate','Guest import metadata is seven-entry fixture; table is built by production lift_patch_imports']},indent=2))
