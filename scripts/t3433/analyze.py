"""Re-read collected T3432 originals. No instrumentation or reconstructed events.
Run with Python from this worktree; outputs go to canonical out/t3433.
"""
import json,hashlib,importlib.util,re
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3433';O.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def save(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(t):
 s=importlib.util.spec_from_file_location(t,W/'scripts'/t/'read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
report={}
for c in load(R/'out/t3432/receipt.json')['collections']:
 label=c['label'];manifest=load(R/c['manifest']);verified=[]
 for f in manifest['files']:
  p=R/f['local'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];verified.append(str(p))
 run=R/('out/t3432/'+label)/c['build'];run=next(p for p in run.iterdir()if p.is_dir())
 nro=R/('out/'+label.lower())/(label+('-JOINT-ME1.nro' if label=='T3350' else '-OFF-ME1.nro'))
 assert sha(nro)==c['sha256'];assert nro.read_bytes()[64:80].hex()==c['build']
 session=(run/'session.partial').read_text();assert 'RUN_BEGIN build='+c['build']+' run='+run.name in session
 off=mod('t3279').analyze(run);save(label+'-off.json',off)
 if label in ('T3350','T3264'):
  receipt=dict(manifest=c['manifest'],local_run=str(run),build=c['build'],run=run.name);save(label+'-legacy-spec.json',receipt)
  legacy=mod('t3251').read(str(O/(label+'-legacy-spec.json')));save(label+'-legacy-raw.json',legacy)
  sp=importlib.util.spec_from_file_location('correct',W/'scripts/t3271/correct.py');cm=importlib.util.module_from_spec(sp);sp.loader.exec_module(cm);save(label+'-legacy.json',cm.correct(legacy))
 mark=set((int(a),int(b))for a,b in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',(run/'emergency.log').read_text()));assert len(mark)==1
 tramo,ns=mark.pop();spec=dict(nro=str(nro),nro_sha256=c['sha256'],build=c['build'],run=run.name,marker=dict(tramo=tramo,timestamp_ns=ns),capture=ns,generation=1,session_log=str(run/'session.partial'),overlay_log=str(run/'emergency.log'),joint_trace=str(run/'joint-main.jsonl'),frame_trace=str(run/'frame-cpu-waits.jsonl'),tickets_trace=str(run/'MISSING.tickets.json'),image_run=str(run),cp_binding_role='CP',phase='joint',epoch=3)
 if label=='T3350':
  save(label+'-joint-spec.json',spec);save(label+'-joint.json',mod('t3299').read(spec))
 texts={p.name:p.read_text(errors='replace')for p in run.glob('*.log')}
 selected={k:[l for l in v.splitlines()if re.search(r'(ERROR|error|timeout|CP.*(close|fail)|JOINT|CAPTURE_SCENE)',l) and 'SAMPLER'not in l and 'heartbeat'not in l]for k,v in texts.items()if k in ('emergency.log','t8-fatal.log','t8-upstream.log','terminal.log')}
 save(label+'-selected-errors.json',selected)
 report[label]=dict(run=str(run),verified_files=len(verified),nro_sha256=sha(nro),identity_verified=True,run_end='RUN_END build='+c['build']+' run='+run.name in session,off_events=[json.loads(l)for l in (run/'off-autobench.jsonl').read_text().splitlines()],files=[p.name for p in run.iterdir()],off_eligible=off.get('eligible'),windows=[{k:v for k,v in w.items()if k!='intervals'}for w in off.get('windows',[])],scene_mark=load(run/'scene-mark.json'),missing_joint_originals=[n for n in ('joint-main.jsonl','frame-cpu-waits.jsonl')if not(run/n).exists()],ticket_files=[p.name for p in run.glob('*.tickets.json')])
save('analysis.json',report)
print(json.dumps({k:{a:v for a,v in r.items()if a in ('verified_files','run_end','off_eligible','windows','missing_joint_originals','ticket_files')}for k,r in report.items()},indent=2))

legacy={label:load(O/(label+'-legacy.json')) for label in report}
comparison=[]
for a,b in zip(legacy['T3350']['windows'],legacy['T3264']['windows']):
 comparison.append(dict(window_index=a['index'],T3350_wall_ms=a['wall_ms_per_completed_publication'],T3264_wall_ms=b['wall_ms_per_completed_publication'],difference_ms=a['wall_ms_per_completed_publication']-b['wall_ms_per_completed_publication'],T3350_main_ms=a['main_ms_per_completed_publication'],T3264_main_ms=b['main_ms_per_completed_publication'],T3350_CP_ms=a['cp_ms_per_completed_publication'],T3264_CP_ms=b['cp_ms_per_completed_publication'],accepted_seconds=[a['seconds'],b['seconds']]))
save('comparison.json',dict(unit='ms per completed lift_vc_present publication',descriptive_only=True,improvement_accredited=False,windows=comparison,limits=['Different accepted window intervals; no exact paired geometry.', 'Scene/save/camera equivalence unaccredited; T3350 scene_ready null, observation invalid.', 'No joint/frame/ticket originals: C0-C3, losses, admitted/waited association and wait types unavailable, not zero.', 'CPU totals may overlap; wall minus main minus CP is not a measured wait.', 'OFF DONE and RUN_END do not establish joint acquisition closure.']))
