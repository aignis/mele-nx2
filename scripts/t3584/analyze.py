"""Analyze T3581 originals with frozen T3536/T3251/T2677/T3271 readers; exclude F1."""
import hashlib,json,subprocess,types,re
from pathlib import Path
R=Path('V:/masseffect/me1-sw2') if Path('V:/').exists() else Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3584';O.mkdir(exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def path(s):
 s=s.replace('\\','/');return R/s[len('V:/masseffect/me1-sw2/'):] if s.lower().startswith('v:/masseffect/me1-sw2/') else R/s
raw=subprocess.check_output(['git','show','0f2f5509130e3e5864501759e42ff4ba11e404f2:scripts/t3536/compare.py'])
m=types.ModuleType('frozen_compare');m.__file__=str(W/'scripts/t3536/compare.py');exec(compile(raw,m.__file__,'exec'),m.__dict__)
m.NROS={'T3264':R/'out/t3557/F4/T3557-F4-OVERLAY-FIX-ME1.nro','T3490':R/'out/t3557/BLACKBOX/T3557-BLACKBOX-OVERLAY-FIX-ME1.nro'}
runs=[x for x in load(R/'out/t3581/runs.json')if x['variant']!='F1'];manifest=load(R/'out/t3581/manifest.sha256.json');rows={};integrity={};closure={}
for run in runs:
 p=path(run['local']);entries=[x for x in manifest['files']if path(x['local']).parent.resolve()==p.resolve()]
 assert len(entries)==run['files']==21
 for e in entries:
  f=path(e['local']);assert f.stat().st_size==e['bytes'] and sha(f)==e['sha256']
 assert sum(e['bytes']for e in entries)==run['bytes']
 integrity[run['variant']]=dict(files=len(entries),bytes=run['bytes'],files_sha256={Path(x['local'].replace('\\','/')).name:x['sha256']for x in entries})
 mf=O/(run['variant']+'-manifest.json');save(mf,dict(files=entries))
 spec=O/(run['variant']+'-spec.json');save(spec,dict(manifest=str(mf),local_run=str(p),build=run['build'],run=run['run']))
 session=(p/'session.partial').read_text();tel=(p/'t8-telemetry.log').read_text();terminal=(p/'terminal.log').read_text();events=[json.loads(l)for l in (p/'off-autobench.jsonl').read_text().splitlines()if l.strip()]
 assert 'build='+run['build']+' run='+run['run'] in session
 closure[run['variant']]=dict(build=run['build'],run=run['run'],nro_sha256=run['nro_sha256'],events=events,session_run_end='RUN_END build='+run['build']+' run='+run['run'] in session,telemetry_run_end='RUN_END build='+run['build']+' run='+run['run'] in tel,last_terminal=terminal.splitlines()[-1],mutex_records=[dict(line=i,text=l)for i,l in enumerate(terminal.splitlines(),1)if re.search(r'event=(mutex_|svcBreak)',l)],scene=load(p/'scene-mark.json'))
 if run['variant']=='MUTEX_DIAGNOSTIC':
  nro=R/'out/t3573/T3573-F4-MUTEX-DIAGNOSTIC-ME1.nro';assert sha(nro)==run['nro_sha256'];closure[run['variant']]['performance_excluded']=True
 else:
  label='T3264'if run['variant']=='F4'else'T3490';rows[run['variant']]=m.analyze(label,spec);assert rows[run['variant']]['nro_sha256']==run['nro_sha256']
result=dict(task='T3584',integrity=integrity,closure=closure,control=rows['F4'],candidate=rows['BLACKBOX'],comparison=m.compare(rows['F4'],rows['BLACKBOX']),reader=dict(commit='0f2f5509130e3e5864501759e42ff4ba11e404f2',blob_sha256=hashlib.sha256(raw).hexdigest(),adaptation='Only NROS mapping changed in memory to exact corrected T3557 artifacts; original algorithms/gates unchanged'),limits=['100 s MARK/DONE protocol; metrics only accepted complete SAMPLER intervals within 35-55/55-75/75-95 s windows, not the entire 100 s.','Scene/save/camera equivalence unaccredited: numerical differences are descriptive, not causal improvement.','Unit is ms per completed lift_vc_present publication, not guest frames/FPS or GPU execution time.','T3573 timing excluded; absence of mutex error records in a completed run does not prove root cause repaired.','F1 excluded entirely; assigned to E1.'])
result['reader']['dependencies']={str(p.relative_to(W)):sha(p)for p in [W/'scripts/t3251/read.py',W/'scripts/t2677/extract.py',W/'scripts/t3271/correct.py']}
result['window_summary']={k:[dict(index=w['index'],seconds=w['seconds'],publications=w['completed_publications'],ms_per_publication=w['wall_ms_per_completed_publication'])for w in x['measurement']['windows']]for k,x in rows.items()}
result['context_summary']={k:dict(scene_ready=x['scene']['observation'].get('scene_ready'),valid=x['scene']['observation'].get('valid'),loaded_world_package=x['scene']['observation'].get('loaded_world_package'),observed_clock_sets=x['observed_clocks_mhz'])for k,x in rows.items()}
save(O/'comparison.json',result)
print(json.dumps(dict(comparison=result['comparison'],closures={k:dict(events=v['events'],session_end=v['session_run_end'],telemetry_end=v['telemetry_run_end'],mutex_records=len(v['mutex_records']))for k,v in closure.items()},eligibility={k:dict(eligible=v['eligible'],reasons=v['reasons'])for k,v in rows.items()})))
