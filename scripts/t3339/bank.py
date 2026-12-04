import json,subprocess,hashlib,importlib.util,copy
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3339';O.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
run=max((p for p in (O/'producer').glob('complete-*')if (p/'inventory.json').exists()),key=lambda p:p.stat().st_mtime)
spec=load(R/'out/t3334/controlled-spec.json')
for key,name in [('joint_trace','joint-main.jsonl'),('frame_trace','frame-cpu-waits.jsonl')]:spec[key]=str(run/name)
for key,pattern in [('tickets_trace','*.tickets.json'),('segments_trace','*.segments.json')]:spec[key]=str(next(run.glob(pattern)))
s=(W/'scripts/t3332/replay.py').read_text(encoding='utf-8-sig').replace("O=R/'out/t3333'","O=R/'out/t3339/render'").replace("B=Path('/tmp/me1-build/t3333-replay')","B=Path('/tmp/me1-build/t3339-replay')");a=s.index('run=sorted(');b=s.index('\nraw=',a);s=s[:a]+'run=Path('+repr(str(run))+')'+s[b:];exec(compile(s,'renderer-replay','exec'),dict(__file__=str(W/'scripts/t3332/replay.py')))
spec['renderer_evidence']=load(O/'render/spec.json');image=load(R/'out/t3338/spec.json');spec['image_adapter']=dict(image_run=image['image_run'],image=dict(path=image['image'],sha256=sha(image['image'])),receipt=dict(path=image['receipt'],sha256=sha(image['receipt'])))
sp=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);r=m.read(spec);(O/'joint-spec.json').write_text(json.dumps(spec,indent=2));(O/'joint-result.json').write_text(json.dumps(r,indent=2));print('core',r['core_complete'],'clock',r['clock_coverage'],'presentation',r['presentation_cut_coverage'],'issues',r['issues'])
# Adapter's original positive witness accepted under its OWN identity, foreign joint rejected.
sp=importlib.util.spec_from_file_location('image_bridge',W/'scripts/t3339/images.py');im=importlib.util.module_from_spec(sp);sp.loader.exec_module(im);positive=dict(image['identity'],image_adapter=spec['image_adapter']);q=im.read(positive);assert q['accepted'],q
assert not r.get('image_adapter',{}).get('accepted');assert not r['complete']
(O/'image-adapter-result.json').write_text(json.dumps(dict(own_identity=q,joint_identity=r.get('image_adapter'),reason='Original OFF telemetry build/run/mark differ from joint originals; not missing adapter implementation.'),indent=2))
assert r['core_complete'],r['issues'];assert all(f['cp_cpu_ns']is not None for f in r['frames'])
