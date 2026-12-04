"""Reader gates over retained originals; no producer or lifecycle rerun."""
import json,copy,importlib.util,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3339'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sp=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);spec=load(O/'joint-spec.json');tests=[]
for case in ['missing-CP','foreign-renderer']:
 q=copy.deepcopy(spec)
 if case=='missing-CP':
  raw=[json.loads(l)for l in Path(q['frame_trace']).read_text().splitlines()]
  for r in raw:
   if r.get('kind')=='cut':r['threads']=[t for t in r['threads']if t['slot']==-1]
  path=O/'negative-missing-CP.jsonl';path.write_text(''.join(json.dumps(r)+'\n'for r in raw));q['frame_trace']=str(path)
 else:q['renderer_evidence']=load(R/'out/t3333/spec.json')
 r=m.read(q);assert not r['core_complete'] and not r['complete'];(O/('negative-'+case+'-result.json')).write_text(json.dumps(r,indent=2));tests.append(dict(case=case,issues=r['issues']))
p=load(O/'joint-result.json');assert p['core_complete'] and p['clock_coverage'] and p['presentation_cut_coverage'] and not p['complete']
(O/'reader-gates.json').write_text(json.dumps(dict(status='PASS',cases=tests,limits='CP samples removed only in explicit negative fixture; native producer originals unchanged.'),indent=2))
d=load(R/'out/t3336/delivery.json');d.update(task='T3339',repository_commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3339-ready'],text=True).strip(),binary_source_commit=load(R/'out/t3336/link-selection.json')['source_commit'],reader_result=str(O/'joint-result.json'),reader_result_sha256=sha(O/'joint-result.json'),image_adapter_result=str(O/'image-adapter-result.json'),image_adapter_result_sha256=sha(O/'image-adapter-result.json'),core_complete=True,clock_coverage=True,presentation_cut_coverage=True,complete=False,global_pass=False)
d['pending']=['T3338 adapter is implemented and accepts its original OFF telemetry; that original build/run/marker differs from joint producer, so joint coverage rejects foreign telemetry. Need original OFF telemetry from the SAME root, not an adapter investigation.','Physical scene_ready/camera/save identity, effective scene context and Horizon guarantees unaccredited','Review/ISA of exact canonical binary out/t3336/T3336-JOINT-ME1.nro'];d['bank']='out/t3339/producer';d['bank_scope']='SDK adapter queries real live CP worker at C0..C3 under controlled OS clock; native segments retain independent CPU; no proration. Renderer hook replays SAME original endpoints. No NRO execution.'
(O/'delivery.json').write_text(json.dumps(d,indent=2));print('PASS strict CP/renderer negatives; canonical NRO unchanged; image adapter foreign-session block explicit')
