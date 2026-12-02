"""One include tree per test, using effective baseline bytes; no mixed pragma-once copies."""
from pathlib import Path
import json,shutil,sys,hashlib
S=Path(sys.argv[1]);D=Path(sys.argv[2]);D.mkdir(parents=True,exist_ok=True);B=json.loads((S/'scripts/t1749/inputs.json').read_text());C=json.loads((S/'scripts/t1743_blackbox/changes.json').read_text());files=B['files'];copied={}
# Exact effective fatal chain dependencies + wrapper-only headers from baseline.
for row in B['units']:
 for key in row['dependencies']:
  f=files[key]
  if not f['project']:continue
  name=Path(f['git_path']).name
  if name not in ('blackbox116.h','journal115.h','va1354.h','sparse1357.h','commands116.h','capture116.h','render116.h','lift_abort_context.h','lift_abnormal_exit.h','lift_session.h','lift_log_paths.h','lift_log_paths.c','exit_hooks.cpp'):continue
  data=(S/C.get(key,f['git_path'])).read_bytes()
  if name in copied:assert copied[name]==data,(name,key)
  copied[name]=data
for n,data in copied.items():(D/n).write_bytes(data)
for n in ('renderer_lab_v1.h','renderer_lab_state.h','renderer_lab_impl.h','forwarding.cpp','stress.cpp'):shutil.copyfile(S/'scripts/t1743_blackbox'/n,D/n)
# Existing CPU service fixture remains a double; interceptor and Dump are real.
T=S/'scripts/t1743/tests/suite'
s=(T/'fatal_test.cpp').read_text();s=s.replace('T1745_TEST_QUIET','TEST_CAPTURE_DISABLED').replace('RendererLabV1::Quiet()','!RendererLabBlackbox::Recording()').replace('RendererLabV1::ApplyAtIdleBoundary()','RendererLabBlackbox::ApplyAtIdleBoundary()').replace('renderer_lab_v1_request(TEST_CAPTURE_DISABLED)','renderer_lab_v1_request(TEST_CAPTURE_DISABLED?2:0)')
s=s.replace('bool Reserve(uint64_t n){','bool Reserve(uint64_t n,unsigned){').replace('void Release(uint64_t n){','void Release(uint64_t n,unsigned){')
s=s.replace('namespace T881 {', 'namespace T514 { struct Snapshot { uint64_t total_committed,total_limit,host_visible_committed,host_visible_limit; }; inline Snapshot Capture(){return {committed.load(),Limit,0,Limit};} }\nnamespace TerminalGPU { inline void Reservation(bool,int,uint64_t,unsigned) {} }\nnamespace T881 {')
(D/'fatal_test.cpp').write_text(s);shutil.copyfile(T/'exit_fixture.cpp',D/'exit_fixture.cpp')
effective=next(f for f in B['files'].values() if f['project'] and Path(f['git_path']).name=='t196_buffer_diag.cpp')
raw=(S/effective['git_path']).read_text();start=raw.index('VKAPI_ATTR VkResult VKAPI_CALL allocate_trace(');end=raw.index('\n}\n}',start)+2;body=raw[start:end];(D/'allocate_trace_body.h').write_text(body)
(D/'effective-body-proof.json').write_text(json.dumps({'source_git_path':effective['git_path'],'source_sha256':hashlib.sha256((S/effective['git_path']).read_bytes()).hexdigest(),'body_sha256':hashlib.sha256(body.encode()).hexdigest(),'service_doubles':['T514 two-argument Reserve/Release and Capture snapshot','TerminalGPU Reservation telemetry','Vulkan allocation returns injected -2']},indent=2))
for n in ('lift_log_paths.c','lift_session.h','lift_abort_context.h','lift_abnormal_exit.h'):
 if not (D/n).exists():shutil.copyfile(S/'scripts/t1743/tests/source'/n,D/n)
for n in ('read_blackbox.py',):shutil.copyfile(T/n,D/n)
print('test source files',len(list(D.iterdir())))
