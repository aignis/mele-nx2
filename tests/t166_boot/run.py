#!/usr/bin/env python3
"""SDK production main -> logger/session -> nxlink seam, Linux filesystem services.
Not a Horizon emulator. Failed calls injected individually before RUN_BEGIN.
"""
from pathlib import Path
import subprocess,sys,json,os,fcntl,resource
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;S=R/'runtime/switch/source'
O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=False)
resource.setrlimit(resource.RLIMIT_CORE,(0,0));commands=[]
def run(cmd,**kw):
 c=list(map(str,cmd));p=subprocess.run(c,text=True,capture_output=True,**kw)
 commands.append(dict(command=c,rc=p.returncode));(O/'commands.json').write_text(json.dumps(commands,indent=2))
 assert p.returncode==0,(c,p.stdout,p.stderr)
 return p
sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
flags=['-O2','-g','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DLIFT_NOLOG','-DME1_FAST_HLE=1','-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS','-DLIFT_T73_SIX_CORE','-DME1_AUDIO','-DLIFT_TRACE_RING=0','-DLIFT_NAME=diagnostic160','-I'+str(S)]
# SDK-compile the entire production entry translation unit.
run([sdk+'gcc',*flags,'-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/portlibs/switch2/include','-I'+str(R/'runtime/bare'),'-c',S/'runtime_lift.c','-o',O/'main.o'])
(O/'lift_build_identity.h').write_text('#define LIFT_BUILD_ID "0123456789abcdef0123456789abcdef"\n')
for source in ['lift_session','lift_nro_io']:
 run([sdk+'gcc',*flags,'-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-I'+str(O),'-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/portlibs/switch2/include','-I'+str(R/'runtime/bare'),'-c',S/(source+'.c'),'-o',O/(source+'-sdk.o')])

fixture=(R/'tests/t149_run_logs/fixture.c').read_text()
fixture=fixture.replace('#include "switch.h"','#include "switch.h"\n#include <sys/syscall.h>')
fixture=fixture.replace('(void)s;(void)n;','(void)syscall(SYS_write,2,s,n);')
fixture=fixture.replace('"../../runtime/switch/source/', '"'+str(S)+'/')
if '--baseline' in sys.argv:
 old=run(['git','show','3933e8b2:runtime/switch/source/lift_session.c'],cwd=R).stdout
 (O/'baseline_session.c').write_text(old)
 fixture=fixture.replace(str(S/'lift_session.c'),str(O/'baseline_session.c'))
(O/'fixture_debug.c').write_text(fixture)
linux=['-U_FORTIFY_SOURCE','-D_FORTIFY_SOURCE=0','-O2','-g','-ffunction-sections','-fdata-sections','-I'+str(O),'-I'+str(S),'-I'+str(R/'tests/t149_run_logs/include'),'-I'+str(R/'tests/e2_session/include')]
run(['aarch64-linux-gnu-gcc',*linux,*flags,'-c',R/'tests/t160_boot/entry_fixture.c','-o',O/'fixture.o'])
# Insert an open failure below the real production routing code, not above it.
paths=(S/'lift_log_paths.c').read_text().replace('__real_open','test_real_open')
(O/'paths.c').write_text(paths)
run(['aarch64-linux-gnu-gcc',*linux,'-c',O/'paths.c','-o',O/'paths.o'])
def syms(obj,mode):return {l.split()[-1] for l in run([sdk+'nm',mode,obj]).stdout.splitlines() if l.split()}
needed=syms(O/'main.o','-u')|syms(O/'fixture.o','-u')
defined=syms(O/'fixture.o','--defined-only')|syms(O/'main.o','--defined-only')|syms(O/'paths.o','--defined-only')
libc={'__stack_chk_guard','__errno_location','__assert_fail','__stack_chk_fail','_Exit','abort','atexit','clock_gettime','close','fflush','fopen','fputs','fsync','memcpy','memset','mkdir','open','printf','puts','readlink','snprintf','stat','stdout','stderr','strchr','strcmp','strcpy','strlen','strncmp','strrchr','strstr','syscall','vsnprintf','write','getenv','fprintf','__real_atexit','__real_write','__real_fsync','__real_close','__real_open'}
data={'guest','lift_hle_calls','lift_thread_switches','lift_last_shim'}
libc.update({'fclose','fread','fseek','ftell','putchar'})
libc.update(x for x in needed if x.startswith('__aarch64_') or x.endswith('_chk'))
missing=needed-defined-libc-{'t149_vulkan_failure'}
text='.text\n'
for name in sorted(missing-data):text+=f'.global {name}\n{name}: b unexpected_platform\n'
text+='.bss\n.balign 8\n'
for name in sorted(missing&data):text+=f'.global {name}\n{name}: .zero 8\n'
(O/'uncalled_stubs.S').write_text(text)
run(['aarch64-linux-gnu-gcc','-c',O/'uncalled_stubs.S','-o',O/'stubs.o'])
exe=O/'normal-entry'
run(['aarch64-linux-gnu-gcc','-static','-pthread','-Wl,--gc-sections','-Wl,--wrap=open,--wrap=fopen,--wrap=freopen,--wrap=abort,--wrap=atexit,--wrap=write,--wrap=fsync,--wrap=close,--wrap=snprintf',O/'main.o',O/'fixture.o',O/'paths.o',O/'stubs.o','-o',exe])
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
lock.seek(0);before=json.load(lock);assert before.get('owner') is None,before
lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T166',pid=os.getpid(),exclusive=True,output=str(O)),lock);lock.flush()
results=[]
try:
 for case in (['normal'] if '--baseline' in sys.argv else ['normal','atexit','format','write','fsync','write-all']):
  d=O/case;d.mkdir();(d/'sdmc:').mkdir();dirs=[]
  for repeat in range(2 if case=='normal' else 1):
   env=dict(os.environ,T160_FAULT='' if case=='normal' else case,T166_EXCLUSIVE='1')
   p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],cwd=d,env=env,text=True,capture_output=True,timeout=20)
   (d/f'{repeat}.stdout').write_text(p.stdout);(d/f'{repeat}.debug').write_text(p.stderr)
   runs=sorted((d/'sdmc:/me1/runs/0123456789abcdef0123456789abcdef').iterdir())
   if '--baseline' in sys.argv:
    assert p.returncode in [-6,134]
    assert 'operation=start.atexit result=0 errno=0' in p.stderr
    assert 'operation=begin.open result=-1 errno=5' in p.stderr
    assert 'operation=start.RUN_BEGIN result=0 errno=5' in p.stderr
    assert len(runs)==2*(repeat+1)
    results.append(dict(case='baseline-double-writer',repeat=repeat,rc=p.returncode,status='EXPECTED_FAILURE'))
    continue
   if case=='normal':
    assert p.returncode==0,(p.returncode,p.stderr);path=d/p.stdout.strip();dirs.append(path)
    text=(path/'session.partial').read_text();assert 'RUN_BEGIN' in text and 'NORMAL_MAIN_AFTER_RUN_BEGIN' in text and 'RUN_END' in text
    assert 'operation=begin.reuse result=5 errno=0' in p.stderr
    assert 'operation=begin.open' not in p.stderr
    assert 'operation=main.enter' in p.stderr and 'operation=main.session.ready' in p.stderr
    assert 'operation=start.identity result=1' in p.stderr
    assert f'run={path.name} path={path.relative_to(d)}/session.partial' in p.stderr
   else:
    assert p.returncode in [-6,134],(case,p.returncode,p.stderr)
    operation='start.atexit' if case=='atexit' else 'begin.'+('write' if case=='write-all' else case)
    errno_value={'atexit':12,'open':13,'format':84,'write':28,'write-all':28,'fsync':5,'close':5}[case]
    marker=f'operation={operation} result=-1 errno={errno_value}'
    assert marker in p.stderr,(case,p.stderr)
    assert len(runs)==2 # Retry preserves first failed directory.
    for path in runs:
     if case!='write-all':assert marker in (path/'emergency.log').read_text()
     assert (path/f'boot-failure-{operation}-r-1-e{errno_value}').is_dir()
   results.append(dict(case=case,repeat=repeat,rc=p.returncode,runs=[str(x) for x in runs],status='PASS'))
  if case=='normal' and '--baseline' not in sys.argv:assert len(set(dirs))==2
finally:
 lock.seek(0);lock.truncate();json.dump(dict(owner=None,status='released',previous_owner='E1 T166',pid=None,exclusive=False),lock);lock.flush();fcntl.flock(lock,fcntl.LOCK_UN)
(O/'result.json').write_text(json.dumps(dict(scope='SDK production main, Linux filesystem fixture; not Horizon',results=results),indent=2))
print('T166_BASELINE_EXPECTED_FAILURE' if '--baseline' in sys.argv else 'T166_NORMAL_ENTRY_SINGLE_WRITER_AND_FIVE_FAILURES_PASS')
