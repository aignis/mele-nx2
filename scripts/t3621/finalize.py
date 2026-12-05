"""Finalize Fase 0 inventory and parallelism evidence; never changes build outputs."""
import collections,hashlib,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3621';P=R/'out/t3615'
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
plan=load(O/'plan.json');rows=load(O/'results.json');report=load(O/'measurement.json');prior=load(P/'measurement.json');loads=load(O/'load.json')
events=[]
for r in rows:
 if r['status'] not in ['MISSING_SOURCE','DEADLINE_NOT_STARTED']:
  events.extend([(r['start_s'],1),(r['start_s']+r['duration_s'],-1)])
n=peak=0
for _,d in sorted(events):n+=d;peak=max(n,peak)
report['peak_overlapping_worker_intervals']=peak
report['prior_jobs4_compilation_wall_s']=prior['main_compilation_wall_s']
report['comparison_limit']='Jobs4 main batch plus separately measured supplements versus jobs12 unified effective batch; no full-build speedup claim'
report['memory_total_kib']=loads[0]['mem_kib']['MemTotal'];report['swap_free_initial_kib']=loads[0]['mem_kib']['SwapFree'];report['memory_available_initial_kib']=loads[0]['mem_kib']['MemAvailable']
report['blocker_count']=len([r for r in rows if r['status']!='PASS'])
report['parallelism_reason']='12 compiler worker slots requested and used; no throttling needed. System memory/load recorded every 2s; other agents may contribute to totals.'
save('measurement.json',report)
byname={r['name']:r for r in rows};save('source-inventory.json',[dict(name=u['name'],group=u['group'],source=u['resolved_source'],source_scope=u['source_scope'],source_sha256=u['source_sha256'],status=byname[u['name']]['status'],recipe_type='existing_shell_transformation' if u.get('shell') else 'compile',template=u['template']) for u in plan['units']])
save('phase1-impediments.json',dict(compile_blockers=load(O/'final-blockers.json'),inherited_configuration_blockers=prior['configuration_blockers'],source_boundary=dict(tree_snapshot_units=sum(u['source_scope']=='tree_snapshot' for u in plan['units']),external_units=sum(u['source_scope']=='external_retained' for u in plan['units']),external_sources='Absolute /home vendor paths retained; individual identities in source-inventory.json; not rehomed or repaired',configuration='Historical heterogeneous flags; complete commands in plan.json; common configuration unresolved',generated='Missing generated support stays missing; guest corpus frozen and not regenerated'),link='Not attempted; 268-unit partial coverage does not establish a complete clean NRO',provenance='Measurement only; scratch objects must not replace delivery objects'))
print(json.dumps(report,indent=2))
