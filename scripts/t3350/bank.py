"""Join final native originals, selected renderer hook and retained same-root OFF originals."""
import json,subprocess,hashlib,importlib.util,copy
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3350'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
run=max((p for p in (O/'producer').glob('complete-*')if (p/'inventory.json').exists()),key=lambda p:p.stat().st_mtime)
spec=load(R/'out/t3342/joint-spec.json')
for key,name in [('joint_trace','joint-main.jsonl'),('frame_trace','frame-cpu-waits.jsonl')]:spec[key]=str(run/name)
for key,pattern in [('tickets_trace','*.tickets.json'),('segments_trace','*.segments.json')]:spec[key]=str(next(run.glob(pattern)))
originals={str(p):sha(p)for p in run.iterdir()if p.is_file()}
s=(W/'scripts/t3332/replay.py').read_text(encoding='utf-8-sig').replace("O=R/'out/t3333'","O=R/'out/t3350/render'").replace("B=Path('/tmp/me1-build/t3333-replay')","B=Path('/tmp/me1-build/t3350-replay')");a=s.index('run=sorted(');b=s.index('\nraw=',a);s=s[:a]+'run=Path('+repr(str(run))+')'+s[b:];exec(compile(s,'renderer-replay','exec'),dict(__file__=str(W/'scripts/t3332/replay.py')))
spec['renderer_evidence']=load(O/'render/spec.json')
sp=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);result=m.read(spec)
assert result['core_complete']and result['clock_coverage']and result['presentation_cut_coverage']and result['image_interval_complete'],result['issues']
assert not result['scene_coverage']and not result['complete']
scene=load(run/'scene-mark.json');assert scene['identity_valid']and not scene['observation_valid']and scene['scene_ready']is None
lines=(run/'scene-lines.log').read_text();assert 'acquisition_complete=1 physical_context_complete=0'in lines
assert load(run/'counters.json')==dict(expected=11,started=11,finished=11,opened=0,finalize=1,error=0)
# Preserve rejection gates on the final reader, without rerunning old producers.
negative=[]
for case in ['foreign-renderer','missing-CP','foreign-image-build','foreign-image-run','foreign-image-mark']:
 q=copy.deepcopy(spec)
 if case=='foreign-renderer':q['renderer_evidence']=load(R/'out/t3333/spec.json')
 elif case=='missing-CP':
  raw=[json.loads(line)for line in Path(q['frame_trace']).read_text().splitlines()]
  for item in raw:
   if item.get('kind')=='cut':item['threads']=[t for t in item['threads']if t['slot']==-1]
  path=O/'negative-missing-CP.jsonl';path.write_text(''.join(json.dumps(item)+'\n'for item in raw));q['frame_trace']=str(path)
 elif case=='foreign-image-build':q['build']='f'*32
 elif case=='foreign-image-run':q['run']='f'*32
 else:q['marker']['timestamp_ns']+=1
 r=m.read(q)
 if case=='foreign-renderer':assert not r['presentation_cut_coverage']
 elif case=='missing-CP':assert not r['core_complete']
 else:assert not r.get('image_adapter',{}).get('accepted')
 negative.append(dict(case=case,issues=r['issues']))
for row in load(R/'out/t3347/preparation.json')['retained_evidence']:assert sha(row['path'])==row['sha256']
assert all(sha(p)==h for p,h in originals.items())
(O/'joint-spec.json').write_text(json.dumps(spec,indent=2));(O/'joint-result.json').write_text(json.dumps(result,indent=2))
(O/'bank-result.json').write_text(json.dumps(dict(status='PASS_FINAL_NATIVE_AND_RETAINED_OFF_CONTRACTS',native_run=str(run),originals_sha256=originals,retained_OFF=str(R/'out/t3342/producer.json'),lifecycle=str(R/'out/t3330/lifecycle/results.json'),lifecycle_sha256=sha(R/'out/t3330/lifecycle/results.json'),lifecycle_cases=13,lifecycle_rerun=False,negative_checks=negative,acquisition_closed=True,visual_evidence='Controlled 1x1 fixture image and synthetic renderer outcomes only; final physical HUD and scene image unobserved',physical_context_complete=False,scene_ready=None,observation_valid=False,observation_reason=scene['observation_reason'],complete=False,global_pass=False,limits=['SDK CPU/clocks/presentation controlled; scene anchors absent by fixture; actual observer and mark coordinator execute.','OFF sampler is retained separate same-root execution, not a physical integral session.','Bank is not NRO execution; Horizon semantics, physical image/context and auto-exit remain unobserved.']),indent=2))
print('PASS final joint/clock/presentation/OFF contracts; closure 11/11/11/0 finalize=1; scene_ready=null; 13 lifecycle cases retained')

