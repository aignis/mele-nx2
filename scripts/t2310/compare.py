"""Compare only typed, stationary, sampled THOR-2 references; no physical FPS claim."""
from pathlib import Path
import json,hashlib,re,statistics
R=Path('V:/masseffect/me1-sw2/out');O=R/'t2310-f3-thor2';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
raw=[json.loads(x) for x in (O/'snapshots.jsonl').read_text().splitlines()];base=raw[0]['witness'];assert all(dict(x['witness'],monotonic=base['monotonic'])==base for x in raw)
assert base['logical_map']=='MapNOR01' and base['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
def env(p):
 line=next(x for x in (p/'run.sh').read_text().splitlines() if x.startswith('env -i '));return dict(re.findall(r'(ME1_[A-Z0-9_]+)=([^ ]+)',line))
a=env(O);b=env(R/'t2049-f1');allowed={'ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES'};difference={k:[a.get(k),b.get(k)] for k in a.keys()|b.keys() if a.get(k)!=b.get(k)};assert set(difference)<=allowed,difference
manual=lambda p:next(x['sha256'] for x in json.loads((p/'save-inventory.json').read_text())['files'] if 'John00_01.ps4sav' in x['relative'])
assert manual(O)==manual(R/'t2049-f1')
m=json.loads((O/'thor-manifest.json').read_text());ref=json.loads((R/'t2049-f1/manifest.json').read_text());old={x['path']:x['sha256'] for x in ref['retained_inputs']};retained=[x for x in m['retained_inputs'] if not x['corpus']];assert all(old[x['path']]==x['sha256'] for x in retained)
rows=[];results={}
for phase,path in [('F0','t2021-f0'),('F1a','t2021-f1a'),('F1','t2049-f1'),('F3','t2310-f3-thor2')]:
 p=R/path/'results.json'
 if not p.exists():rows.append(dict(phase=phase,status='REFERENCE_ABSENT'));continue
 x=json.loads(p.read_text());results[phase]=x;v=x['summary']['submitflip_s'];rows.append(dict(phase=phase,source=str(p),source_sha256=sha(p),submitflip_s=v,cpu_ms_frame=x['summary']['cpu_ms_frame'],counters_frame=x['summary']['calls_frame'],comparison_scope='Same typed stationary protocol; F1 primary reference; F0/F1a historical phase context.'))
previous=None
for row in rows:
 if row.get('submitflip_s'):
  value=row['submitflip_s']['mean'];row['delta_F0_descriptive_percent']=100*(value/results['F0']['summary']['submitflip_s']['mean']-1)
  row['previous_available_phase']=previous['phase'] if previous else None
  row['delta_previous_descriptive_percent']=100*(value/previous['submitflip_s']['mean']-1) if previous else None
  previous=row
f3=results['F3']['summary']['submitflip_s']['mean'];f1=results['F1']['summary']['submitflip_s']['mean'];f0=results['F0']['summary']['submitflip_s']['mean']
report=dict(task='T2310',status='PASS_F3_THOR2_CPU_BANK_ONLY',rows=rows,primary_reference='F1',F3_delta_F1_percent=100*(f3/f1-1),F3_delta_F0_descriptive_percent=100*(f3/f0-1),runtime_inputs_identical_to_F1=len(retained),environment_differences=difference,manual_save_sha256=manual(O),absent=['F2: renderer THOR-2 not applicable; no equivalent CPU reference supplied.','F3 HLE/fast-HLE/lookup calls per frame: retired TLS counters unavailable to external reader; null is not zero.'],limits=['SubmitFlip requests, not rendered FPS or Switch physical performance.','Three stationary sampled windows; sequential boundary reads, actual elapsed denominator.','Differences against historical F0/F1a include the intervening phase changes; no isolated PF attribution.','No corpus/runtime changes; same F3 ELF7d26caaa.'])
(O/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['status','F3_delta_F1_percent','F3_delta_F0_descriptive_percent','runtime_inputs_identical_to_F1']}));print(json.dumps(results['F3']['summary'],indent=2))

proof=json.loads((O/'startup-proof.json').read_text());assert proof['originals_unchanged'] and proof['local_working_seed_unchanged'] and not proof['fatal_lines']
assert proof['stop_reason']=='semantic_stability_complete'
result=json.loads((O/'result.json').read_text());assert result['status']=='PASS_F3_THOR2_MEASURED'
result['stable_seconds']=raw[-1]['witness']['monotonic']-raw[0]['witness']['monotonic']
result['measurement_summary']=results['F3']['summary'];result['scope']='THOR-2 CPU bank:30s stabilization and3x60s stationary windows with typed restoration at every boundary. No graphics, physical Switch or isolated PF gain claim.'
result['evidence_sha256']={name:sha(O/name) for name in ['snapshots.jsonl','results.json','comparison.json','top20.json','startup-proof.json','device/startup.log.gz','perf-raw.txt','cpu.perf']}
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n')
