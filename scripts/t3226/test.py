from pathlib import Path
import subprocess,json,time,shutil
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3226');B=Path('/tmp/me1-build/t3226-test');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
# Preserve the exact T3192 collector implementation, outside the mutable worktree.
S=B/'source';shutil.copytree(W/'runtime/switch/source',S,dirs_exist_ok=True)
for name in ['t3187_frame.cpp','t3187_ledger.h','lift_frame_accounting.h']:(S/name).write_bytes(subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','a3ea2259:runtime/switch/source/'+name]))
collector=S/'t3187_frame.cpp'
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:])
inc=['-I'+str(S),'-I'+str(W/'runtime/switch/source'),'-I'+str(W/'runtime/bare')];wrap=['-Wl,--wrap='+n for n in ['lift_frame_wait_begin_detail','lift_frame_wait_end','malloc','calloc','realloc']]
for native in [False,True]:
 cc='gcc'if native else 'aarch64-linux-gnu-gcc';cxx='g++'if native else 'clang++-19';flags=['-O1','-g','-pthread','-ffunction-sections','-fdata-sections',*inc];flags+=['-fsanitize=address,undefined']if native else []
 for name,src in [('fixture',W/'scripts/t3226/fixture.c'),('core',W/'runtime/switch/source/lift_heap_core.c')]:run([cc,'-std=c11','-D_GNU_SOURCE',*flags,'-c',str(src),'-o',str(B/(name+'.o'))],name+('-native'if native else '')+'-build.log')
 cxxflags=[]if native else ['--target=aarch64-linux-gnu','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/backward']
 run([cxx,*cxxflags,'-std=c++23',*flags,'-c',str(collector),'-o',str(B/'collector.o')],'collector-build.log');binary=B/('native'if native else 'qemu.elf');linker='g++'if native else 'aarch64-linux-gnu-gcc';libs=[]if native else ['/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm'];run([linker,*flags,*wrap,'-Wl,--gc-sections',str(B/'fixture.o'),str(B/'core.o'),str(B/'collector.o'),*libs,'-o',str(binary)],'link.log')
 for mode in ['off','on']:
  trace=O/(('native-'if native else 'qemu-')+mode+'-'+str(time.time_ns())+'.jsonl');command=([str(binary)]if native else ['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(binary)])+[str(trace),mode];run(command,('native-'if native else 'qemu-')+mode+'.log')
  if mode=='off':assert not trace.exists()
  else:
   rows=[json.loads(l)for l in trace.read_text().splitlines()];wait=[r for r in rows if r['kind']=='wait_boundary'and r['op']in [1,2]];assert len(wait)==2 and all(r['type']==3 for r in wait);assert wait[0]['resource'] and wait[0]['token']==wait[1]['token'];assert wait[1]['wall_end']-wait[0]['wall_end']>=10000000;assert next(r for r in rows if r['kind']=='closed')['loss']==0
  print('PASS',('ASAN_UBSAN'if native else 'QEMU'),mode,flush=True)
(O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU_ASAN_UBSAN',collector_commit='a3ea2259',scope='Actual lift_heap.c fast malloc and allocator core; real two pthreads/mutex contention. Actual T3192 collector, injected main CPU provider using monotonic clock; wait duration is real, CPU ticks are not a physical CPU measurement. No recursive malloc/calloc/realloc during collector callbacks. OFF emits no file; ON records exactly one LOCK pair, uncontended emits none.'),indent=2))
