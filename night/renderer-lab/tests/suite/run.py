import argparse,json,subprocess,os,signal,resource,hashlib,shutil,fcntl,atexit
from pathlib import Path
from read_blackbox import read,read_session
HERE=Path(__file__).resolve().parent
BASE=HERE/'source'
SYS=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot')
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--arch',choices=['host','arm64','both'],default='both');a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
inc=out/'include';inc.mkdir()
for name in ['va1354.h','journal115.h']:shutil.copy2(BASE/name,inc/name)
def run(cmd,log):
 with (out/log).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=90)
 if r.returncode:raise RuntimeError(f'{r.returncode}: {out/log}')
# Exercise the actual interceptor body with CPU service doubles, no GPU waits.
source=(HERE/'source/t196_buffer_diag.cpp').read_text()
start=source.index('VKAPI_ATTR VkResult VKAPI_CALL allocate_trace(')
end=source.index('\n}\n}',start)+2
(inc/'allocate_trace_body.h').write_text(source[start:end])
results=[]
if a.arch!='host':
 lock=Path('/home/icasula/qemu-bank.lock').open('r+')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);old=json.load(lock);assert not old.get('owner'),old
 def owner(value):lock.seek(0);lock.truncate();json.dump(value,lock);lock.flush()
 owner(dict(owner='E1 T1353 fatal gate',pid=os.getpid()))
 atexit.register(lambda:owner(dict(owner=None,status='released',previous_owner='E1 T1353 fatal gate')))
for arch in (['host','arm64'] if a.arch=='both' else [a.arch]):
 binary=out/('fatal-'+arch)
 runtime_cmd=(['gcc'] if arch=='host' else ['/usr/lib/llvm-19/bin/clang','--target=aarch64-linux-gnu','--sysroot='+str(SYS)])+['-D__SWITCH__','-ffunction-sections','-fdata-sections','-I'+str(HERE.parent/'source'),'-c',str(HERE.parent/'source/lift_log_paths.c'),'-o',str(out/('runtime-'+arch+'.o'))]
 run(runtime_cmd,arch+'-runtime-build.log')
 common=['-DT1745_TEST_QUIET='+os.environ.get('T1745_QUIET','1'),'-I'+str(BASE),'-Wl,--gc-sections',str(out/('runtime-'+arch+'.o')),'-std=c++23','-O2','-pthread','-I'+str(HERE/'source'),'-I'+str(inc),str(HERE/'fatal_test.cpp'),str(HERE/'exit_fixture.cpp'),str(HERE/'source/exit_hooks.cpp'),'-Wl,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func','-o',str(binary)]
 if arch=='host':cmd=['g++']+common;prefix=[]
 else:
  lib=SYS/'usr/lib/aarch64-linux-gnu'
  cmd=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13','-B/usr/aarch64-linux-gnu/lib','--sysroot='+str(SYS),'-stdlib=libc++','-fexperimental-library','-nostdlib++','-nostdinc++','-isystem',str(SYS/'usr/lib/llvm-19/include/c++/v1'),'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-L/usr/lib/gcc-cross/aarch64-linux-gnu/13']+common+['-lc++','-lc++abi']
  prefix=['qemu-aarch64-static','-cpu','max','-L',str(SYS),'-E','LD_LIBRARY_PATH='+str(lib)]
 (out/(arch+'-build.json')).write_text(json.dumps(cmd,indent=2));run(cmd,arch+'-build.log')
 for mode in ['normal','partial','eintr','error','zero','fsync','statusfail','concurrent','concurrent_abort','concurrent_oom','timeout','reentrant','abort','assert','assert_libc','oom','oom_fatal','oom_error','busy','binaryfail','interrupted','oom_denied']:
  path=out/(arch+'-'+mode+'.bin')
  q=subprocess.run(prefix+[str(binary),mode,str(path)],capture_output=True,timeout=25,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
  (out/(arch+'-'+mode+'.log')).write_bytes(q.stdout+q.stderr)
  assert q.returncode==(-signal.SIGABRT if mode in ['concurrent_abort','abort','assert','assert_libc'] else (77 if mode=='interrupted' else 0)),(arch,mode,q.returncode)
  if mode in ['concurrent_abort','abort','assert','assert_libc']:
   runtime=Path(str(path)+'.runtime').read_bytes();assert len(runtime)==272,(mode,len(runtime))
   if arch=='arm64':assert int.from_bytes(runtime[264:272],'little')==1
  data=path.read_bytes();starts=[];pos=0
  while True:
   pos=data.find(b'116 dump hook=',pos)
   if pos<0:break
   starts.append(pos);pos+=1
  if mode in ['oom_fatal','concurrent_oom']:
   assert len(starts)==2 and read_session(path)['complete']
   for i,start in enumerate(starts):
    segment=out/(arch+'-oom-fatal-'+str(i)+'.bin');segment.write_bytes(data[start:starts[i+1] if i+1<len(starts) else len(data)]);assert read(segment)['complete']
  report=read(segment if mode in ["oom_fatal","concurrent_oom"] else path);(out/(path.name+'.json')).write_text(json.dumps(report,indent=2))
  assert report['complete']==(mode not in ['error','zero','statusfail','binaryfail','oom_error','busy','interrupted']), (arch,mode,report)
  status=Path(str(path)+'.status').read_text()
  if mode in ['error','zero','fsync','busy','binaryfail','oom_error']:assert 'state=error' in status
  elif mode=='interrupted':assert 'state=writing' in status and 'state=complete' not in status
  elif mode=='timeout':assert 'state=wait_timeout' in status and 'state=complete' in status
  elif mode=='statusfail':assert 'state=status_error errno=9' in Path(str(path)+'.journal').read_text()
  else:assert 'state=complete' in status
  if mode.startswith('oom'):assert 'reason=reserve_minus2 phase=before_recovery' in status
  if mode in ['abort','assert','assert_libc']:assert 'phase=before_exit' in status
  if mode=='busy':assert 'errno=16' in status
  results.append(dict(arch=arch,mode=mode,rc=q.returncode,complete=report['complete'],records=report['recovered_records']))
  print(arch,mode,'PASS',flush=True)
 # Record truncation boundaries, including a T1353-like EOF after 21 records.
 data=(out/(arch+'-normal.bin')).read_bytes();full=read(out/(arch+'-normal.bin'))
 cuts={0,1,len(data)-1}
 for ring in full['rings']:cuts.update([ring['offset'],ring['offset']+8,ring['offset']+31])
 for row in full['records']:cuts.update([row['offset'],row['offset']+8,row['offset']+16,row['offset']+16+row['size']-1])
 tmp=out/(arch+'-truncated.bin')
 for cut in cuts:
  tmp.write_bytes(data[:cut]);partial=read(tmp);assert not partial['complete'] and partial['partial']['offset']<=cut
 if not full['records']:continue
 row=full['records'][21];tmp.write_bytes(data[:row['offset']]);partial=read(tmp)
 assert partial['recovered_records']==21 and partial['partial']['ring']==1 and partial['partial']['offset']==row['offset']
 (out/(arch+'-eof21.json')).write_text(json.dumps(partial,indent=2))
(out/'result.json').write_text(json.dumps(dict(results=results,passed=True),indent=2))
