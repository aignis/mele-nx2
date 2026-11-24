"""Actual lift_vc_init error paths with a dequeued, retained priority callback."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,subprocess,sys
r=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
spec=importlib.util.spec_from_file_location('callback_overlay',r/'scripts/t8_callback_drain_overlay.py');overlay=importlib.util.module_from_spec(spec);spec.loader.exec_module(overlay)
def take(s,marker):
 a=s.index(marker);b=s.index('{',a);e=b+1;depth=1
 while depth:
  if s[e]=='{':depth+=1
  elif s[e]=='}':depth-=1
  e+=1
 return s[a:e]
base=r/'out/callback-drain-build-20261124'
h=(base/'include/video_core/renderer_vulkan/vk_scheduler.h').read_text()
cpp=(base/'src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text();assert overlay.NORMAL in cpp and overlay.PRIORITY in cpp
backend=r/'renderer/switch_videocore/abi/backend.cpp';new=backend.read_text()
old=subprocess.check_output(['git','-C',str(r),'show','9957a150:renderer/switch_videocore/abi/backend.cpp'],text=True)
fixture=(r/'tests/e2_callback_drain/init_fixture.cpp.in').read_text()
fixture=fixture.replace('ENQUEUE_METHODS',take(h,'    void DeferOperation(')+take(h,'    void DeferPriorityOperation(')).replace('CALLBACK_METHODS',overlay.NORMAL+'\n'+overlay.PRIORITY).replace('DRAIN_BODY',take(new,' void drain(){'))
commands=[]
def run(cmd,label,expected=0):
 cmd=list(map(str,cmd))
 def no_core():resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=subprocess.run(cmd,cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,preexec_fn=no_core)
 (out/(label+'.log')).write_text(p.stdout);commands.append({'command':cmd,'rc':p.returncode,'expected':expected});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 assert p.returncode==expected,p.stdout[-4000:]
 return p.stdout
for sanitized in [False,True]:
 tag='san' if sanitized else 'o2';flags=['-O2','-g']
 if sanitized:flags+=['-fsanitize=address,undefined','-fno-sanitize-recover=all']
 objects=[]
 for name in ['lift_session','lift_profile_integration']:
  obj=out/(name+'-'+tag+'.o');objects.append(obj)
  run(['gcc','-std=gnu11',*flags,'-Iruntime/switch/source','-c',r/('runtime/switch/source/'+name+'.c'),'-o',obj],name+'-'+tag)
 source=out/(tag+'.cpp');source.write_text(fixture.replace('INIT_BODY',take(new,'extern "C" int lift_vc_init(')))
 executable=out/tag
 run(['g++','-std=c++23',*flags,'-pthread','-no-pie','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),source,*objects,'-Wl,--wrap=fsync','-Wl,--wrap=lift_session_append_fatal','-o',executable],tag+'-build')
 for mode in range(6):
  directory=out/(tag+'-'+str(mode));directory.mkdir();fatal=mode in (1,2,3)
  log=run(['timeout','20',executable,mode,directory],tag+'-'+str(mode),-6 if fatal else 0)
  if fatal:
   assert 'INIT_FATAL_PERSISTED_PRIORITY_HELD arena_live=1 destroyed=0 api_unlocked=1 fsync=1' in log
   text=(directory/'t8-fatal.log').read_text()
   assert 'build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002 tick=' in text
   assert 'FATAL_SHUTDOWN' in text and 'drain_failed=1 abandoned=1' in text and 'CP stopped with incomplete work' in text
   assert 'RUN_END' not in text and 'NEGATIVE_CONTEXT_DESTRUCTION' not in log
  else:assert 'INIT_DRAIN_SAFE_PASS mode='+str(mode) in log
 # Parent ownership behavior is the negative control; Context destructor catches
 # destruction of a retained callback destination and aborts immediately.
 if sanitized:
  source=out/'before.cpp';source.write_text(fixture.replace('INIT_BODY',take(old,'extern "C" int lift_vc_init(')))
  executable=out/'before'
  run(['g++','-std=c++23',*flags,'-pthread','-no-pie','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),source,*objects,'-Wl,--wrap=fsync','-Wl,--wrap=lift_session_append_fatal','-o',executable],'before-build')
  directory=out/'before-1';directory.mkdir();log=run(['timeout','20',executable,1,directory],'before-1',-6)
  assert 'NEGATIVE_CONTEXT_DESTRUCTION_WITH_PRIORITY_HELD' in log
  assert 'FATAL_SHUTDOWN' not in (directory/'t8-fatal.log').read_text()
(out/'source-hashes.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [backend,r/'scripts/t8_callback_drain_overlay.py',r/'tests/e2_callback_drain/init_fixture.cpp.in',r/'tests/e2_callback_drain/init_run.py',r/'runtime/switch/source/lift_session.c',r/'runtime/switch/source/lift_profile_integration.c']},indent=2)+'\n')
print('INIT_DRAIN_FAILURE_REAL_FATAL_SINK_O2_ASAN_UBSAN_PASS',flush=True)
