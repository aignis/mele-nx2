"""T1515 (stat del guardado): ARM64 Linux provider integration, not Horizon."""
from pathlib import Path
import subprocess,shutil,json,hashlib,fcntl,os
O=Path('/mnt/v/masseffect/me1-sw2/out/129-savedata-stat-prepared/qemu');O.mkdir(exist_ok=True)
P=O.parents[1]/'126-savedata-stat';S=P/'source';SYS=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot')
def run(c,n):
 r=subprocess.run(c,capture_output=True,text=True,timeout=120);(O/(n+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(n,r.returncode,r.stderr[-2500:]);return r
# Retain the producer's actual assertions/setup; omit only unused x86 signal/reader scaffold.
t=(P/'recipe/statcheck.c').read_text();g=t[t.index('static uint8_t g['):t.index('static int32_t kstat(')]
g=g.replace('static uint64_t guard=0x5e150200aabbccdd;','')
a=g.index('static void crash(');b=g.index('static size_t wlen16(');g=g[:a]+g[b:]
a=g.index('static size_t wlen16(');b=g.index('static void p32(');g=g[:a]+g[b:]
setup=t[t.index(' assert(!lift_savedata_set_root'):t.index(' const char*mode=')]
tests=t[t.index(' uint64_t a[38]={0},r=0xfeedface;'):]
text='#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <assert.h>\n#include "lift_savedata.h"\n'+g+'int main(int argc,char**argv){assert(argc==3);uint64_t file_size=0;'+setup+tests
(O/'check.c').write_text(text)
commands=[]
for backend in ['posix','switch']:
 defs=['-D__SWITCH__'] if backend=='switch' else []
 c=['aarch64-linux-gnu-gcc','-O2','-fPIE','-std=gnu11',*defs,'-I'+str(S),'-c',str(S/'lift_savedata.c'),'-o',str(O/('provider-'+backend+'.o'))];commands.append(c);run(c,'compile-provider-'+backend)
 c=['aarch64-linux-gnu-gcc','-O2','-fPIE','-std=gnu11',*defs,'-I'+str(S),'-c',str(O/'check.c'),'-o',str(O/('check-'+backend+'.o'))];commands.append(c);run(c,'compile-check-'+backend)
cpp=['clang++-19','--target=aarch64-linux-gnu','--sysroot='+str(SYS),'--gcc-toolchain=/usr','-stdlib=libc++','-std=c++23','-O2','-fPIE','-I'+str(S/'psf_upstream')]
for n in ['lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
 c=cpp+['-c',str(S/n),'-o',str(O/(Path(n).stem+'.o'))];commands.append(c);run(c,'compile-'+Path(n).stem)
results=[]
lock=Path('/home/icasula/qemu-bank.lock').open('r+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert not json.load(lock).get('owner')
def owner(v):lock.seek(0);lock.truncate();json.dump(v,lock);lock.flush()
owner(dict(owner='E2 T1515 (stat del guardado)',pid=os.getpid()))
try:
 for backend in ['posix','switch']:
  c=cpp+['-pie',str(O/('check-'+backend+'.o')),str(O/('provider-'+backend+'.o')),str(O/'lift_savedata_psf.o'),str(O/'psf.o'),'-L'+str(SYS/'usr/lib/aarch64-linux-gnu'),'-o',str(O/('stat-'+backend))];commands.append(c);run(c,'link-'+backend)
  root=Path('/home/icasula/e2-t1515-compose129/out/t1515')/('input-'+backend);root.parent.mkdir(parents=True,exist_ok=True);assert not root.exists(),'isolated input already exists'
  shutil.copytree(P.parent/'126-real-profile-load/input-copy',root)
  (root/'268435457/M1.GamerProfile/link').symlink_to('/etc/passwd')
  c=['qemu-aarch64-static','-cpu','cortex-a72','-L',str(SYS),'-E','LD_LIBRARY_PATH='+str(SYS/'usr/lib/aarch64-linux-gnu'),str(O/('stat-'+backend)),'unused',str(root)];commands.append(c);r=run(c,'run-'+backend)
  assert 'STAT_CHECK PASS' in r.stdout
  results.append(dict(backend=backend,status='PASS',binary_sha256=hashlib.sha256((O/('stat-'+backend)).read_bytes()).hexdigest()))
finally:owner(dict(owner=None,status='released',previous_owner='E2 T1515 (stat del guardado)'))
(O/'commands.json').write_text(json.dumps(commands,indent=2))
(O/'result.json').write_text(json.dumps(dict(status='PASS',results=results,scope='ARM64 Linux build of exact provider source: RO mount, Stat ABI120 and errors; not Switch objects/Horizon or original x86 reader',unit_tests_credited='Producer host sanitizers/native reader reused; this is ARM64 integration control'),indent=2))
print('QEMU PASS POSIX + Switch-path ARM64 provider Stat ABI120')
