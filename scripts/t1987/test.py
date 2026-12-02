"""QEMU contracts using actual F0/candidate providers; H01 ABI fixture retained."""
from pathlib import Path
import subprocess,fcntl,sys,re,json,os,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
root=Path(os.environ['T1987_SOURCE_ROOT']);out=Path('/mnt/v/masseffect/me1-sw2/out/t1987-hle-routing');tmp=Path('/tmp/me1-build/t1987');here=Path(__file__).resolve().parent;base=Path('/tmp/me1-build/t1958/final-src');frozen=Path('/home/icasula/e2-t1173-hle-indexed')
common=['-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE']
incs=['-I'+str(p) for p in [root/'runtime/switch/source',root/'runtime/bare',root/'runtime/switch/savedata',base/'runtime/switch/source',base/'runtime/bare',frozen/'out/codex-imports/final',frozen/'out/pd3-gen',frozen/'out/lift-gen']]
def run(n,c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=120);(out/(n+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(n,p.returncode,(p.stdout+p.stderr)[-3500:]);return p.stdout
for mode in ['baseline','candidate']:
 source=base if mode=='baseline' else root
 shim=(source/'runtime/switch/source/sw_libc_shims125.c').read_text().replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
 shim='extern long host_sh_call(unsigned long,unsigned long*);\n'+shim;(tmp/(mode+'-shim.c')).write_text(shim)
 for test in ['provider','cache']:
  files=[source/'runtime/switch/source/lift_sync.c',source/'runtime/bare/libm_shims.c',tmp/(mode+'-shim.c'),here/(test+'-fixture.c')]
  if test=='cache':files += [source/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','heap','heap_core','equeue','videoout']]
  exe=tmp/(mode+'-'+test)
  run('build-'+mode+'-'+test,['aarch64-linux-gnu-gcc',*common,*incs,*(['-DTEST_CANDIDATE'] if mode=='candidate' else []),*files,'-lm','-Wl,--gc-sections',*(['-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait'] if test=='cache' else []),'-o',exe])
  with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX);print(run('qemu-'+mode+'-'+test,['qemu-aarch64-static',exe]),flush=True)
for test in ['provider','cache']:
 logs=[(out/('qemu-'+mode+'-'+test+'.log')).read_text() for mode in ['baseline','candidate']]
 d=[re.search(r'DIGESTS.*',log).group(0) for log in logs];assert(d[0]==d[1]),d
print('PASS baseline and candidate QEMU provider/cache contracts; independent digests equal')
