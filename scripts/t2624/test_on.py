"""Frozen isolated ON path, reused MPSC tests, native and real ARM/QEMU threads."""
from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,fcntl,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(sys.argv[1]);C=sys.argv[2];O.mkdir(parents=True,exist_ok=False);S=O/'source';S.mkdir()
data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',C,'runtime','scripts/t2624'])
with tarfile.open(fileobj=io.BytesIO(data))as t:t.extractall(S,filter='data')
rows=[]
def run(name,cmd,timeout=120):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,cwd=S,timeout=timeout);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,(p.stdout+p.stderr)[-3000:]);rows.append(dict(name=name,command=list(map(str,cmd)),stdout=p.stdout[-1000:]));print(name,'PASS',flush=True)
P=S/'runtime/switch/source';inc=['-I'+str(P),'-I'+str(S/'runtime/bare')];flags=['-O1','-g','-pthread','-DLIFT_FLIP_DIAGNOSTIC=1','-DLIFT_RUNTIME_TRACE=0']
test=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','fcffee02:scripts/t2230/test.cpp']);(O/'mpsc.cpp').write_bytes(test)
run('mpsc-build',['clang++-19','-std=c++23','-O1','-pthread','-fsanitize=address,undefined','-DT2217_TRACE=1','-I'+str(P/'t2624_private'),O/'mpsc.cpp','-o',O/'mpsc'])
run('mpsc',[O/'mpsc'])
cross=O/'cross';cross.mkdir()
if len(sys.argv)>3:deb=Path(sys.argv[3])
else:
 run('download-headers',['apt-get','download','libstdc++-13-dev-arm64-cross']);deb=next(S.glob('libstdc++-13-dev-arm64-cross*.deb'))
# Only real header files: Windows backing does not permit Debian symlinks.
package=subprocess.check_output(['dpkg-deb','--fsys-tarfile',str(deb)])
with tarfile.open(fileobj=io.BytesIO(package))as t:
 for member in t:
  if member.isfile() and member.name.startswith('./usr/aarch64-linux-gnu/include/'):
   q=cross/member.name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(t.extractfile(member).read())
headers=cross/'usr/aarch64-linux-gnu/include/c++/13'
sources=['lift_trace_capture.c','lift_trace_capture_switch.c','lift_overlay.c']
for mode,cc,cxx in [('native','gcc',['clang++-19','-fsanitize=address,undefined']),('arm','aarch64-linux-gnu-gcc',['clang++-19','--target=aarch64-linux-gnu','-nostdlib++','-nostdinc++','-isystem',str(headers),'-isystem',str(headers/'aarch64-linux-gnu'),'-isystem','/usr/aarch64-linux-gnu/include'])]:
 objs=[]
 for name in sources:
  obj=O/(mode+'-'+name+'.o');run('compile-'+mode+'-'+name,[cc,*flags,*(['-fsanitize=address,undefined']if mode=='native'else []),*inc,'-c',P/name,'-o',obj]);objs.append(obj)
 exe=O/('capture-'+mode)
 run('link-'+mode,[*cxx,'-std=c++23',*flags,*inc,P/'t2624_trace.cpp',S/'scripts/t2624/capture_bank.cpp',*objs,'-o',exe,*(['/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-lm']if mode=='arm'else [])])
 for case in ['happy','cancel','timeout','prestop']:
  out=O/(mode+'-'+case);out.mkdir()
  with open('/home/icasula/qemu-bank.lock','a')as lock:
   fcntl.flock(lock,fcntl.LOCK_EX);run(mode+'-'+case,[exe,out,case]if mode=='native'else ['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',exe,out,case])
  if case=='prestop':continue
  meta=json.loads((out/'flip-trace-120.json').read_text());assert meta['persistence_verified'] and meta['status'][10] and not meta['status'][9]
  assert meta['configuration']['runtime_trace']==0 and meta['configuration']['isolated_flip_trace']==1
  assert meta['window_complete']==(case=='happy')
  if case=='happy':
   assert meta['completed_flips']==120 and not meta['lost'] and not meta['unmapped_or_unstable']
   events=list(struct.iter_unpack('<8Q',(out/'flip-trace-120.bin').read_bytes()));assert len(events)==meta['persisted_records']
   assert [e[0]for e in events]==list(range(1,len(events)+1))
   assert all(meta['window']['start_ns']<=e[1]<=meta['window']['end_ns'] and e[2]>0 for e in events)
   roots={e[5]:e for e in events if e[3]==512};done=[e for e in events if e[3]==522]
   assert len(roots)==121 and len(done)==120 and all(e[4]==e[5] and e[2]!=roots[e[5]][2]for e in done)
   assert all(any(e[3]==k and e[5]==f for e in events) for f in range(1,121) for k in [516,517,518,519,523,524])
(O/'on-tests.json').write_text(json.dumps(dict(commit=C,status='PASS_ISOLATED_ON_PATH',tests=rows,limits=['Producer API exercise with real recorder/UI action/dedicated consumer and filesystem; Vulkan output controlled.','Timeout case injects deterministic future step time; real emitted event clocks/TIDs remain monotonic.']),indent=2))
