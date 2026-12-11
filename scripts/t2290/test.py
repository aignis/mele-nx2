"""Run candidate registry/wrappers/controller/overlay/sink against real Linux pthreads."""
from pathlib import Path
import subprocess,hashlib,json,shutil,os
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2290-native-registry');B=Path('/tmp/me1-build/t2290-bank-v3');O.mkdir(exist_ok=True,parents=True);B.mkdir(exist_ok=False,parents=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
S=W/'runtime/switch/source';R=W/'renderer/base133/layers/01';T=W/'scripts/t2290';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
tracked=[T/'registry.c',T/'platform.c',T/'bank.cpp',T/'linux-libnx/switch.h',S/'lift_native_registry.inc',S/'lift_runtime_trace_thread_wrap.c',S/'lift_trace_capture.c',S/'lift_runtime_trace_sink.cpp',S/'lift_overlay.c',S/'lift_runtime_trace.h',S/'lift_trace_capture.h',S/'lift_overlay.h',S/'lift_session.h',R/'t2217_trace.h',R/'backend.cpp']
for p in tracked:
 blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+p.relative_to(W).as_posix()]);assert p.read_bytes().replace(b'\r\n',b'\n')==blob;p.write_bytes(blob)
commands=[]
def run(cmd,**kw):
 commands.append(cmd);return subprocess.run(cmd,check=True,**kw)
flags=['-D_GNU_SOURCE','-D__SWITCH__','-DLIFT_RUNTIME_TRACE=1','-DT2217_TRACE=1','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(T/'linux-libnx'),'-I'+str(S),'-I'+str(R)]
objects=[]
for p in [T/'registry.c',T/'platform.c',S/'lift_runtime_trace_thread_wrap.c',S/'lift_trace_capture.c']:
 obj=B/(p.stem+'.o');run(['gcc','-std=c11',*flags,'-c',str(p),'-o',str(obj)]);objects.append(str(obj))
# Overlay uses the production host implementation of UI input (no platform graphics).
obj=B/'overlay.o';run(['gcc','-std=c11',*[x for x in flags if x!='-D__SWITCH__'],'-c',str(S/'lift_overlay.c'),'-o',str(obj)]);objects.append(str(obj))
backend=R/'backend.cpp';text=backend.read_text();segment=text[text.index('extern "C" uint64_t t2217_trace_status'):];api=B/'api.cpp';api.write_text('#include "t2217_trace.h"\n'+segment)
exe=B/'bank';run(['g++','-std=c++20',*flags,str(T/'bank.cpp'),str(api),str(S/'lift_runtime_trace_sink.cpp'),*objects,'-Wl,--wrap=threadCreate','-Wl,--wrap=threadClose','-o',str(exe)])
D=O/'capture-v3';D.mkdir(exist_ok=False)
with (O/'bank-v3.log').open('w') as f:run([str(exe),str(D)],stdout=f,stderr=subprocess.STDOUT,timeout=85)
with (O/'capacity.log').open('w') as f:run([str(exe),str(D),'capacity'],stdout=f,stderr=subprocess.STDOUT,timeout=30)
a=json.loads((D/'trace-abi2.json').read_text());assert a['persistence_verified'] and a['io_errno']==0 and a['status'][5]==0 and a['configuration']['native_coverage'].startswith('wrapped_libnx')
run(['python3',str(W/'scripts/t2235/analyze.py'),str(D/'trace-abi2.json'),'--records-bin',str(D/'trace-abi2.bin'),'--out',str(O/'analysis-v3.json')])
assert json.loads((O/'analysis-v3.json').read_text())['status']=='COMPLETE'
import struct,collections
rows=list(struct.iter_unpack('<8Q',(D/'trace-abi2.bin').read_bytes()));closed=set();success=failed=0;cpu=0;generations=collections.defaultdict(set)
for serial,ns,tid,kind,identity,generation,handle,value in rows:
 key=(identity,generation,handle)
 if kind in (137,138,145):assert key not in closed
 if kind==137:cpu+=1
 if kind==136:generations[handle].add(generation)
 if kind==144:
  if value==0:closed.add(key);success+=1
  else:failed+=1
assert success==8 and failed==1 and cpu>0 and any(len(x)>1 for x in generations.values())

(O/'bank.json').write_text(json.dumps(dict(status='PASS_REAL_LINUX_BACKEND_CANDIDATE_SWITCH_PATH',commit=commit,source_blobs_match=True,commands=commands,source_hashes={str(p.relative_to(W)):sha(p) for p in [T/'registry.c',T/'platform.c',T/'bank.cpp',T/'linux-libnx/switch.h',S/'lift_native_registry.inc',S/'lift_runtime_trace_thread_wrap.c',S/'lift_trace_capture.c',S/'lift_runtime_trace_sink.cpp',S/'lift_overlay.c',S/'lift_runtime_trace.h',R/'t2217_trace.h',backend]},backend_api_excerpt_sha256=sha(api),binary_sha256=sha(exe),export_sha256=sha(D/'trace-abi2.bin'),metadata_sha256=sha(D/'trace-abi2.json'),records=a['persisted_records'],successful_closes=success,failed_closes=failed,cpu_samples=cpu,stale_queries=0,limits=['Linux pthread/kernel CPU clock backend, not fabricated ticks or simulated enumeration.','Exact Switch registry branch, wrappers, sink, controller, UI input and exported ABI2 C API excerpt.','Guest-slot producer not instantiated; native snapshot adapter forwards to the actual candidate registry.','Horizon transport/permissions and physical Switch activation remain untested; no debug SVC enumeration.','Linux dead pthread CPU clocks may return ESRCH; candidate records this result instead of inventing final ticks.']),indent=2)+'\n')
print('PASS real backend, concurrent create/close, candidate activation/capture/60s/Stop/export and analyzer COMPLETE')
