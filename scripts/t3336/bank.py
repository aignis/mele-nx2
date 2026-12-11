from pathlib import Path
import json,subprocess,importlib.util,copy,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3336';O.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
spec=load(R/'out/t3334/controlled-spec.json');run=Path(spec['joint_trace']).parent
# Execute the existing renderer hook replay against THESE original endpoints.
s=(W/'scripts/t3332/replay.py').read_text(encoding='utf-8-sig').replace("O=R/'out/t3333'","O=R/'out/t3336/render'").replace("B=Path('/tmp/me1-build/t3333-replay')","B=Path('/tmp/me1-build/t3336-replay')");a=s.index('run=sorted(');b=s.index('\nraw=',a);s=s[:a]+'run=Path('+repr(str(run))+')'+s[b:];exec(compile(s,'same-native-endpoint-replay','exec'),dict(__file__=str(W/'scripts/t3332/replay.py')))
spec['renderer_evidence']=load(O/'render/spec.json')
s=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.read(spec);assert r['tail']['valid']and r['clock_coverage']and r['presentation_cut_coverage'],r['issues'];assert not r['scene_coverage']and not r['complete'];(O/'joint-spec.json').write_text(json.dumps(spec,indent=2));(O/'joint-result.json').write_text(json.dumps(r,indent=2))
foreign=copy.deepcopy(spec);foreign['renderer_evidence']=load(R/'out/t3333/spec.json');q=m.read(foreign);assert not q['presentation_cut_coverage'];(O/'foreign-renderer-result.json').write_text(json.dumps(q,indent=2))
life=load(R/'out/t3330/lifecycle/results.json');assert len(life['cases'])==13
(O/'bank-result.json').write_text(json.dumps(dict(status='PASS_NATIVE_EVENTS_CLOCK_RENDERER_CONTRACT_JOIN',complete=False,issues=r['issues'],lifecycle_reused=str(R/'out/t3330/lifecycle/results.json'),lifecycle_sha256=hashlib.sha256((R/'out/t3330/lifecycle/results.json').read_bytes()).hexdigest(),lifecycle_cases=13,lifecycle_rerun=False,limits=['Renderer outcomes replayed through real hook on original T3334 endpoints; no Vulkan/NRO execution.','OS SDK adapted, affinity simulated; Horizon guarantees unaccredited.','image_run and physical scene_ready/camera/save identity still missing; natural CPU/wall rejection retained.']),indent=2));print('PASS native events/clock -> endpoint-bound renderer originals -> joint reader; scene/image_run incomplete; lifecycle reused')
# Re-read the retained original lifecycle traces; do not execute the 13 producers again.
sp=importlib.util.spec_from_file_location('life_reader',W/'scripts/t3191/read.py');lr=importlib.util.module_from_spec(sp);sp.loader.exec_module(lr);replayed=[]
for case in life['cases']:
 p=R/'out/t3330/lifecycle'/case['case']/'frame-cpu-waits.jsonl';assert hashlib.sha256(p.read_bytes()).hexdigest()==case['trace_sha256']
 try:q=lr.read(p);error=None
 except ValueError as e:q=None;error=str(e)
 assert (q['complete']if q else False)==case['complete'] and error==case['reader_rejection']
 replayed.append(dict(case=case['case'],complete=q['complete']if q else False,rejected=error,original_sha256=case['trace_sha256']))
b=load(O/'bank-result.json');b['lifecycle_originals_reread']=replayed;(O/'bank-result.json').write_text(json.dumps(b,indent=2));print('PASS 13 retained lifecycle originals re-read unchanged; no producers rerun')
