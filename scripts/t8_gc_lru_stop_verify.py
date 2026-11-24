"""Cross-check real callback counters and GC_END; invoke E1's unchanged predictor."""
from pathlib import Path
import sys,subprocess,json,re,struct,importlib.util,hashlib
p=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(p/"tools"))
from read_gc_trace import iter_trace
from decode_gc_submit import decode
# Load E1 exactly at 92cce005. Extend only envelopes for additive non-policy 11..14.
source=subprocess.check_output(['git','-C',p,'show','92cce005:tools/replay_gc_trace_v3.py'])
module_file=root/'e1-replay-92cce005.py';module_file.write_bytes(source)
spec=importlib.util.spec_from_file_location('e1_gc_replay',module_file);sim=importlib.util.module_from_spec(spec);sys.modules[spec.name]=sim;spec.loader.exec_module(sim)
sim.LAYOUTS.update({11:struct.Struct('<5Q2I'),12:struct.Struct('<QIIQQQ'),13:struct.Struct('<QIQi'),14:struct.Struct('<II23Q')})
sim.NAMES.update({11:'ALLOCATION_REQUEST',12:'ALLOCATION_SOURCE',13:'ALLOCATION_RESULT',14:'SUBMIT_SAMPLE'})
sim.LAYOUTS.update({16:struct.Struct('<IQQQIQQQI'),17:struct.Struct('<5Q9I'),18:struct.Struct('<5Q9I'),19:struct.Struct('<4Q4I'),20:struct.Struct('<Q4I'),21:struct.Struct('<4Q2I'),22:struct.Struct('<12Q'),23:struct.Struct('<QQIQQI')})
sim.NAMES.update({16:'BUFFER_ALLOCATION_RELEASE',17:'IMAGE_ALLOCATE',18:'IMAGE_RELEASE',19:'TEXTURE_STATE',20:'PIPELINE_STATE',21:'PIPELINE_EXPOSURE',22:'CLEAN_RECENT_AGE',23:'DMA_BUFFER_EXPOSURE'})
results={}
for case in ['normal','quota','allomit']:
 trace=root/case/'trace.bin';rows=list(iter_trace(trace));status=[r['status'] for r in rows if 'status'in r][-1]
 events=[r for r in rows if 'kind'in r and 'status'not in r]
 assert status['attempted']==status['accepted']==status['written']==len(events)
 assert status['final']==1 and status['queued']==status['fsync_errors']==0
 log=(root/(case+'.log')).read_text()
 assert set(re.findall(r'VUID-[A-Za-z0-9-]+',log)) <= {'VUID-VkDeviceCreateInfo-pNext-pNext'}
 visits,examined,sg,qg=map(int,re.search(r'T8_LRU_VISITS visits=(\d+) examined=(\d+) scan_guard=(\d+) quota_guard=(\d+)',log).groups())
 end=next(r for r in events if r['kind']==9)
 gc_id,candidates,stop,reserved,ec,eb,oc,ob=struct.unpack('<IIB3sIQIQ',end['payload'])
 states=[r for r in events if r['kind']==7]
 assert len(states)==examined<=512
 assert visits==examined+sg+qg and sg+qg<=1
 # v3 candidates includes scan guard, excludes quota guard (quota checked first).
 assert candidates==examined+sg and visits==candidates+qg
 expected={'normal':(513,512,1,0,2,510),'quota':(129,128,0,1,64,64),'allomit':(513,512,1,0,0,512)}[case]
 assert (visits,examined,sg,qg,ec,oc)==expected
 replay=sim.replay(trace)
 assert replay['all_comparisons_match'],replay['first_discrepancy']
 (root/(case+'-e1-replay.json')).write_text(json.dumps(replay,indent=2)+'\n')
 results[case]=dict(visits=visits,examined=examined,scan_guard=sg,quota_guard=qg,gc_end_candidates=candidates,stop_reason=stop,evicted_count=ec,omitted_count=oc,simulator_matches=True,status=status,trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest())
# Reproduce bug in actual upstream header, then verify all shared callback forms.
u=Path.home()/'e3-t5-f952-20261123/upstream'
commands=[]
for label,includes,args in [('pristine',['-I'+str(u/'src')],['negative-control']),('fixed',['-I'+str(root/'include'),'-I'+str(u/'src')],[])]:
 cmd=['clang++-19','-std=c++23','-stdlib=libc++','-O2',*includes,str(p/'tests/t8_lru_stop_contract.cpp'),'-o',str(root/('lru-'+label))];commands.append(cmd)
 subprocess.run(cmd,check=True,capture_output=True)
 output=subprocess.check_output([str(root/('lru-'+label)),*args],text=True)
 (root/('lru-'+label+'.log')).write_text(output)
previous=p/'docs/reports/gc-submit-fatal-20261124/normal/trace.bin'
negative=sim.replay(previous)
assert not negative['all_comparisons_match']
assert negative['first_discrepancy']['category']=='GC_END'
assert negative['first_discrepancy']['computed']['candidates']==513
assert negative['first_discrepancy']['recorded']['candidates']==585
results['negative_previous_trace']=negative['first_discrepancy']
results['replay_source_sha256']=hashlib.sha256(source).hexdigest()
(root/'lru-probe-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
(root/'lru-verify.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
