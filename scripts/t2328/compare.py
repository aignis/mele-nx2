"""Compare AF against the unchanged F3 control under the same typed THOR-2 protocol."""
from pathlib import Path
import json,hashlib,re
R=Path('V:/masseffect/me1-sw2/out');O=R/'t2328-af-variant';C=R/'t2310-f3-thor2';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def env(p):
 line=next(x for x in (p/'run.sh').read_text().splitlines() if x.startswith('env -i '));return dict(re.findall(r'(ME1_[A-Z0-9_]+)=([^ ]+)',line))
a=env(O);b=env(C);diff={k:[a.get(k),b.get(k)] for k in a.keys()|b.keys() if a.get(k)!=b.get(k)};assert set(diff)<={'ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES'}
assert sha(O/'save-inventory.json')==sha(C/'save-inventory.json')
raw=[json.loads(x) for x in (O/'snapshots.jsonl').read_text().splitlines()];base=raw[0]['witness'];assert len(raw)==8 and all(dict(x['witness'],monotonic=base['monotonic'])==base for x in raw)
assert base['logical_map']=='MapNOR01' and base['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
rows=[];results={};previous=None
for phase,name in [('F0','t2021-f0'),('F1a','t2021-f1a'),('F1','t2049-f1'),('F3','t2310-f3-thor2'),('AF','t2328-af-variant')]:
 if phase=='F3':rows.append(dict(phase='F2',status='RENDERER_THOR2_NOT_APPLICABLE_NO_COMPARABLE_CPU_REFERENCE'))
 p=R/name/'results.json'
 if not p.exists():rows.append(dict(phase=phase,status='REFERENCE_ABSENT'));continue
 x=json.loads(p.read_text());s=x['summary'];results[phase]=s;mean=s['submitflip_s']['mean']
 row=dict(phase=phase,source=str(p),source_sha256=sha(p),**s,delta_F0_percent=100*(mean/results['F0']['submitflip_s']['mean']-1),previous_phase=previous['phase'] if previous else None,delta_previous_percent=100*(mean/previous['submitflip_s']['mean']-1) if previous else None)
 rows.append(row);previous=row
report=dict(task='T2328',status='PASS_AF_THOR2_CPU_BANK_ONLY',primary_reference='F3',rows=rows,AF_delta_F3_percent=100*(results['AF']['submitflip_s']['mean']/results['F3']['submitflip_s']['mean']-1),cpu_ms_frame_delta_F3_percent={g:100*(results['AF']['cpu_ms_frame'][g]['mean']/results['F3']['cpu_ms_frame'][g]['mean']-1) for g in ['main','draw-submit','other']},environment_differences=diff,runtime_inputs_identical=46,limits=['ThorCPUbank only; no physicalSwitch or renderer gain claim.','HistoricalF0/F1a/F1 contain other changes; primary comparison only againstF3.','HLE/fast-HLE/lookup per frame unavailable/null; not zero.','AF candidate also conservatively restores PF on mixed local/external exits; no isolated pureAF attribution.'])
def context_weight(directory):
 ids={int(k):v for k,v in json.loads((directory/'results.json').read_text())['identity'].items()};period={};helper={};samples={}
 for line in (directory/'perf-raw.txt').read_text().splitlines():
  m=re.match(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+(.*)',line)
  if not m:continue
  ns,n,tid=int(m[1]),int(m[2]),int(m[3]);role=ids.get(tid,{}).get('role','other');role=role if role in ['main','draw-submit'] else 'other'
  period[role]=period.get(role,0)+ns
  if m[4]=='_recomp_guest_context_v2':helper[role]=helper.get(role,0)+ns;samples[role]=samples.get(role,0)+n
 return {g:dict(helper_period_ns=helper.get(g,0),total_thread_period_ns=ns,helper_samples=samples.get(g,0),sampled_cpu_share_percent=100*helper.get(g,0)/ns) for g,ns in period.items()}
report['context_helper_sampled_weight']={phase:context_weight(path) for phase,path in [('F3',C),('AF',O)]}
report['limits'].append('Context-helper weights are on-CPU sample-period shares, not call counts, blocked time or an exact cost per call.')
(O/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
p=json.loads((O/'startup-proof.json').read_text());assert p['originals_unchanged'] and p['local_working_seed_unchanged'] and not p['fatal_lines'] and p['stop_reason']=='semantic_stability_complete'
r=json.loads((O/'result.json').read_text());assert r['status']=='PASS_AF_THOR2_MEASURED';r['stable_seconds']=raw[-1]['witness']['monotonic']-raw[0]['witness']['monotonic'];r['measurement_summary']=results['AF'];r['evidence_sha256']={n:sha(O/n) for n in ['snapshots.jsonl','results.json','comparison.json','top20.json','startup-proof.json','device/startup.log.gz','perf-raw.txt','cpu.perf']};(O/'result.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(delta_F3=report['AF_delta_F3_percent'],summary=results['AF']),indent=2))
