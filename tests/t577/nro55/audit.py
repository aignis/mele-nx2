from pathlib import Path
import re,sys,json
r=Path(__file__).resolve().parents[3];capture=Path(sys.argv[1]);s=capture.read_text()
assert 'snapshot=1' in s and 'gpu_prefix_proof=0' in s
rows=[]
for line in s.splitlines():
 if line.startswith('T55_ROW '):
  v=dict(re.findall(r'(\w+)=([^ ]*)',line));v['words']=[int(x,16) for x in v['words'].split(',') if x];rows.append(v)
work=[v for v in rows if v['name']=='vkCmdDispatch'];assert len(work)==2
for dims,offset,size in [([2,3,1],16,64),([4,1,1],32,96)]:
 w=next(v for v in work if v['words'][:3]==dims);assert int(w['tick'])==1 and int(w['domain'],16)!=0
 binding=[v for v in rows if v['name']=='work_binding' and v['words'][0]==int(w['ordinal'])];assert len(binding)==1,binding
 assert binding[0]['words'][6:9]==[1,offset,size]
 pipe=next(v for v in rows if v['name']=='pipeline_shaders' and int(v['object'],16)==w['words'][6]);assert pipe['words'][0]!=0
assert any(v['name']=='submit_result' and v['words'][0]==2**64-4 for v in rows)
assert any(v['name']=='submit_wait' and v['tick']=='1' for v in rows)
assert any(v['kind']=='2' and v['last_user']=='1' and v['completed']=='2' and int(v['domain'],16)!=0 for v in rows)
assert any(v['fault']=='8' for v in rows) and any(v['fault']=='2' for v in rows)
hooks=(r/'renderer/switch_videocore/include/t609_vulkan_trace.h').read_text()
fatal=(r/'renderer/switch_videocore/diagnostics/t8_oom_diag.cpp').read_text().split('extern "C" void t33_fatal')[1]
assert not re.search(r'\b(?:vk[A-Z]\w*|vma[A-Z]\w*|Finish|Flush)\s*\(',fatal)
assert not re.search(r'\b(?:fopen|write|fsync|read|open)\s*\(',hooks)
assert 'T55::trace.Dump' in fatal and 'T577::Freeze()' in fatal
progress=(r/'renderer/switch_videocore/include/t577_progress.h').read_text();assert 'prefix_complete=0' in progress and 'vkResetEvent' not in progress and 'vkCmdResetEvent' not in progress
print('PASS real command->binding/range/generation/timeline relation, distinct push state, pipeline->SPIR-V, failed submit result, injected violations, CPU-only fatal static audit, single-use GPU IDs')
