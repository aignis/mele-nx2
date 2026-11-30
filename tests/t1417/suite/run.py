"""QEMU Cortex-A72 test of the rebuilt object and the real T1408 abort chain.
Linux environment adaptation: export hidden _Unwind_* to DSO personalities in a
TEST COPY ONLY; executable sections stay identical. GCC13 supplies Linux FDE
lookup. The private devkit library supplies unchanged SME helpers. No NRO built.
"""
import argparse,json,subprocess,os,signal,resource,hashlib,shutil,fcntl,atexit,struct,sys
from pathlib import Path
from read_blackbox import read
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import sections,tool
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--build',required=True,type=Path)
p.add_argument('--sysroot',type=Path,default=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot'))
a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);build=a.build.resolve();SYS=a.sysroot.resolve()
lock=Path('/home/icasula/qemu-bank.lock').open('r+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert not json.load(lock).get('owner')
def owner(value):lock.seek(0);lock.truncate();json.dump(value,lock);lock.flush()
owner(dict(owner='E1 T1420 unwinder',pid=os.getpid()));atexit.register(lambda:owner(dict(owner=None,status='released',previous_owner='E1 T1420 unwinder')))
def run(cmd,log):
 (out/(log+'.json')).write_text(json.dumps(cmd,indent=2))
 with (out/log).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=90)
 assert r.returncode==0,(r.returncode,str(out/log))
# Make only the test evaluator symbol global, then export _Unwind_* callbacks.
# Production library/member are read-only throughout this test.
probe=out/'probe-unwind.o'
run([tool('objcopy'),'--globalize-symbol=execute_stack_op',str(build/'unwind-dw2.o'),str(probe)],'probe-copy.log')
b=bytearray(probe.read_bytes());shoff=struct.unpack_from('<Q',b,40)[0];sz,n=struct.unpack_from('<HH',b,58)
for i in range(n):
 h=struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*sz)
 if h[1]==2:
  for o in range(h[4],h[4]+h[5],h[9]):
   if b[o+4]>>4 in (1,2):b[o+5]=0
probe.write_bytes(b)
assert sections(probe)==sections(build/'unwind-dw2.o')
inc=out/'include';inc.mkdir()
for name in ['va1354.h','journal115.h']:shutil.copy2(HERE.parent/'inputs'/name,inc/name)
source=(HERE/'source/t196_buffer_diag.cpp').read_text();start=source.index('VKAPI_ATTR VkResult VKAPI_CALL allocate_trace(');end=source.index('\n}\n}',start)+2
(inc/'allocate_trace_body.h').write_text(source[start:end])
runtime=out/'runtime-arm64.o'
run(['/usr/lib/llvm-19/bin/clang','--target=aarch64-linux-gnu','--sysroot='+str(SYS),'-D__SWITCH__','-ffunction-sections','-fdata-sections','-I'+str(HERE.parent/'inputs'),'-c',str(HERE.parent/'inputs/lift_log_paths.c'),'-o',str(runtime)],'runtime-build.log')
lib=SYS/'usr/lib/aarch64-linux-gnu';binary=out/'fatal-arm64'
cmd=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13','-L/usr/lib/gcc-cross/aarch64-linux-gnu/13','--sysroot='+str(SYS),'-stdlib=libc++','-fexperimental-library','-nostdinc++','-isystem',str(SYS/'usr/lib/llvm-19/include/c++/v1'),'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-Wl,--gc-sections','-Wl,--export-dynamic-symbol=_Unwind_*',str(runtime),'-std=c++23','-O2','-pthread','-I'+str(HERE/'source'),'-I'+str(inc),str(HERE/'fatal_test.cpp'),str(HERE/'exit_fixture.cpp'),str(HERE/'source/exit_hooks.cpp'),str(HERE.parent/'unwind_test.cpp'),str(probe),'-lgcc_eh',str(build/'libgcc.a'),'-Wl,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func','-Wl,-Map='+str(out/'link.map'),'-o',str(binary)]
run(cmd,'build.log');prefix=['qemu-aarch64-static','-cpu','cortex-a72','-L',str(SYS),'-E','LD_LIBRARY_PATH='+str(lib)]
results=[]
for mode in ['vg_literal','vg_saved_regx','vg_saved_bregx','vg_saved_get','vg_absent_regx','vg_absent_bregx','vg_absent_get','exceptions']:
 path=out/(mode+'.bin');fatal=mode.startswith('vg_absent')
 q=subprocess.run(prefix+[str(binary),mode,str(path)],capture_output=True,timeout=25,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 (out/(mode+'.log')).write_bytes(q.stdout+q.stderr)
 assert q.returncode==(-signal.SIGABRT if fatal else 0),(mode,q.returncode)
 result=dict(mode=mode,rc=q.returncode)
 if fatal:
  runtime_data=Path(str(path)+'.runtime').read_bytes();assert len(runtime_data)==272
  assert int.from_bytes(runtime_data[264:272],'little')==1
  report=read(path);assert report['complete'];(out/(mode+'.blackbox.json')).write_text(json.dumps(report,indent=2))
  status=Path(str(path)+'.status').read_text();assert 'state=complete' in status and 'phase=before_exit' in status
  result.update(runtime_bytes=272,arm64_registers_present=True,blackbox_complete=True,records=report['recovered_records'])
 results.append(result);print(mode,'PASS',flush=True)
(out/'result.json').write_text(json.dumps(dict(passed=True,cpu='cortex-a72',test_copy_executable_sections_identical=True,linux_adaptation=__doc__,results=results),indent=2))
