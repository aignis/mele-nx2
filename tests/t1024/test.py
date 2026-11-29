from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1024';O.mkdir(parents=True,exist_ok=True)
s=(R/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text();start=s.rfind('struct TimestampRing {');end=s.index('void InitTimestamps',start);a=s.index('void CollectTimestamps',start);b=s.index('void DestroyTimestamps',a)
(O/'query_fixture.cpp').write_text((T/'query_prefix.cpp').read_text()+s[start:end]+s[a:b]+(T/'query_test.cpp').read_text())
w=(R/'runtime/switch/source/lift_threads.c').read_text();a=w.index('static uint64_t lift_wait_ns');b=w.index('static _Thread_local unsigned native_backoff_rounds',a)
(O/'wait_fixture.cpp').write_text((T/'wait_prefix.cpp').read_text()+w[a:b]+(T/'wait_test.cpp').read_text())
h=(R/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text();a=h.index('namespace {\nstruct T33Row');(O/'history_fixture.cpp').write_text((T/'history_prefix.cpp').read_text()+h[a:]+(T/'history_test.cpp').read_text())
log=(R/'renderer/switch_videocore/include/common/logging/log.h').read_text();(O/'logging_fixture.cpp').write_text((T/'logging_prefix.cpp').read_text()+log[log.index('#define LOG_GENERIC'):]+(T/'logging_test.cpp').read_text())
m=(R/'renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp').read_text();a=m.index('extern "C" void t290_memory_sample');b=m.index('extern "C" uint64_t t32_pending_bytes',a);c=m.index('extern "C" void t196_lifetime');d=m.index('extern "C" void t196_vma_begin',c);(O/'memory_fixture.cpp').write_text((T/'memory_prefix.cpp').read_text()+m[c:d]+m[a:b]+(T/'memory_test.cpp').read_text())
a=m.index('VKAPI_ATTR VkResult VKAPI_CALL allocate_trace');b=m.index('\n}\n}\nextern "C"',a)+2;(O/'allocation_fixture.cpp').write_text((T/'allocation_prefix.cpp').read_text()+m[a:b]+(T/'allocation_test.cpp').read_text())
inc=['-I'+str(R/'runtime/switch/source'),'-I'+str(R/'renderer/switch_videocore/include'),'-I'+str(R/'renderer/switch_videocore/diagnostics')]
def run(cmd,log):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/log).write_text(p.stdout+p.stderr);assert p.returncode==0,(cmd,p.stdout,p.stderr);return p.stdout
run(['gcc','-O2','-c',str(R/'runtime/switch/source/lift_overlay.c'),'-o',str(O/'overlay-host.o')],'host-overlay.log')
for name,source in [('alternation',T/'alternation.cpp'),('queries',O/'query_fixture.cpp'),('waits',O/'wait_fixture.cpp'),('queue',T/'queue.cpp'),('statistics',T/'statistics.cpp'),('progress',T/'progress.cpp'),('history',O/'history_fixture.cpp'),('logging',O/'logging_fixture.cpp'),('memory',O/'memory_fixture.cpp'),('allocation',O/'allocation_fixture.cpp')]:
 run(['g++','-std=c++20','-O2','-pthread',*inc,str(source),str(O/'overlay-host.o'),'-o',str(O/name)],name+'-host-build.log')
 print(run([str(O/name)],name+'-host.log'))
run(['g++','-std=c++20','-O2','-pthread',*inc,'-DT8_DIAG_TEST_ROOT="/tmp/t1030-capture/"',str(T/'capture.cpp'),str(R/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp'),str(O/'overlay-host.o'),'-o',str(O/'capture')],'capture-host-build.log')
print(run([str(O/'capture')],'capture-host.log'))
# Build Bionic native ELF with installed Android NDK, stage through Windows paths.
W=Path('/mnt/v/masseffect/me1-sw2/out/t1024');D=W/'native-source';D.mkdir(parents=True,exist_ok=True)
for p in [R/'runtime/switch/source/lift_overlay.c',R/'runtime/switch/source/lift_overlay.h',R/'runtime/switch/source/lift_instrumentation.h',R/'runtime/switch/source/lift_vc_profile.h',R/'renderer/switch_videocore/include/t8_frame_profile.h',R/'renderer/switch_videocore/include/t633_resolution_measure.h',T/'alternation.cpp',T/'capture.cpp',T/'statistics.cpp',T/'progress.cpp',O/'history_fixture.cpp',O/'logging_fixture.cpp',O/'memory_fixture.cpp',O/'allocation_fixture.cpp',R/'renderer/switch_videocore/diagnostics/t514_budget.h',R/'renderer/switch_videocore/include/t577_progress.h',R/'renderer/switch_videocore/include/t1030_stat_counter.h',R/'renderer/switch_videocore/diagnostics/t400_metrics.h',R/'renderer/switch_videocore/diagnostics/t376_metrics.h',R/'renderer/switch_videocore/diagnostics/t31_metrics.h',R/'renderer/switch_videocore/include/t8_diag_switches.h',R/'renderer/switch_videocore/include/t487_gpu_passes.h',R/'renderer/switch_videocore/include/t662_eos.h',R/'renderer/switch_videocore/include/t63_submit_gate.h',O/'query_fixture.cpp',R/'runtime/switch/source/lift_wait_profile.h',O/'wait_fixture.cpp',T/'queue.cpp',R/'runtime/switch/source/lift_t633_queue.h']:
 shutil.copy2(p,D/p.name)
diag=(R/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp').read_text().replace('../../../runtime/switch/source/','')
(D/'t8_diag_switches.cpp').write_text(diag)
def win(p):return 'V:\\masseffect\\me1-sw2\\out\\t1024\\'+str(p.relative_to(W)).replace('/','\\')
cc='/mnt/c/Users/halco/AppData/Local/Android/Sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe'
cxx=cc.replace('clang.exe','clang++.exe')
common=['--target=aarch64-linux-android28','-O2','-I'+win(D)]
run([cc,*common,'-c',win(D/'lift_overlay.c'),'-o',win(D/'overlay.o')],'android-overlay.log')
for name,source in [('alternation','alternation.cpp'),('queries','query_fixture.cpp'),('waits','wait_fixture.cpp'),('queue','queue.cpp'),('statistics','statistics.cpp'),('progress','progress.cpp'),('history','history_fixture.cpp'),('logging','logging_fixture.cpp'),('memory','memory_fixture.cpp'),('allocation','allocation_fixture.cpp')]:
 dest=W/('t1024-'+name)
 run([cxx,*common,'-std=c++20','-static-libstdc++',win(D/source),win(D/'overlay.o'),'-o',win(dest)],name+'-android-build.log')
 shutil.copy2(dest,O/dest.name)
dest=W/'t1024-capture'
run([cxx,*common,'-std=c++20','-static-libstdc++','-DT8_DIAG_TEST_ROOT="/data/local/tmp/me1-bank/t1030-capture/"',win(D/'capture.cpp'),win(D/'t8_diag_switches.cpp'),win(D/'overlay.o'),'-o',win(dest)],'capture-android-build.log')
shutil.copy2(dest,O/dest.name)
a=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
results={}
for name in ['alternation','queries','waits','queue','capture','statistics','progress','history','logging','memory','allocation']:
 exe=W/('t1024-'+name);remote='/data/local/tmp/me1-bank/'+exe.name
 run(a+['push',win(exe),remote],name+'-push.log')
 results[name]=run(a+['shell',f'chmod 700 {remote} && {remote}'],name+'-thor.log')
 assert 'PASS' in results[name]
 shutil.copy2(O/(name+'-thor.log'),W/(name+'-thor.log'))
results['binary_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in W.glob('t1024-*') if p.is_file()};results['serial']='ff1a3e43';results['scope']='native regression fixtures, not full guest or GPU performance'
(O/'thor.json').write_text(json.dumps(results,indent=2));shutil.copy2(O/'thor.json',W/'thor.json');print('THOR PASS',results)
