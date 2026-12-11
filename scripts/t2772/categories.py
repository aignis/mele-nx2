"""Separate residual own-CPU symbol categories without inclusive/callchain attribution."""
from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2772');M=W/'metadata/tasks/T2772';x=json.loads((M/'profile.json').read_text())
# Reuse T2544 parsed self sample rows, preserving all-sample denominator.
import csv,re
rows=[]
for line in (O/'self-report.csv').read_text().splitlines():
 c=next(csv.reader([line]))
 if len(c)<5:continue
 try:n=int(c[1].strip());tid=int(c[2].strip())
 except ValueError:continue
 s=c[4].strip();reason='unclassified native symbol';group='other_native'
 if '[unknown]' in s or s.startswith('0x') or not s:group='unknown';reason='unresolved'
 elif 'lookup' in s or 'dispatch_gen' in s:group='lookup';reason='lookup/dispatch symbol'
 elif s.startswith(('_fn_','L_fn_')):group='translated_guest';reason='translated native guest function/local label'
 elif s.startswith(('_recomp_call_shim','_recomp_indirect_call','_recomp_indirect_jump','_recomp_guest_context_v2','call_guest','guest_call','sw_trampoline','lift_dispatch','me1_dispatch','lift_guest_context')) or 'bridge' in s:group='bridge';reason='native entry/return/context/bridge symbol'
 elif s.startswith(('host_shim_hit','me1_','shim_','sw_lib','lift_fast_','sce','_sce','hle_','lift_hle_')):group='HLE';reason='native HLE/service symbol'
 rows.append(dict(symbol=s,dso=c[3].strip(),samples=n,percent_all_thread_samples=100*n/x['total_thread_samples'],category=group,classification_reason=reason))
assert sum(r['samples'] for r in rows)==x['total_thread_samples']
totals={k:sum(r['samples'] for r in rows if r['category']==k) for k in ['translated_guest','bridge','lookup','HLE','other_native','unknown']}
y=dict(task='T2772',status='PASS_SELF_CPU_RESIDUAL_PROFILE',total=x['total_thread_samples'],unknown_samples=x['unknown_samples'],loss_report=x['loss_report'],categories={k:dict(samples=v,percent_all=100*v/x['total_thread_samples']) for k,v in totals.items()},ranking=sorted(rows,key=lambda r:-r['samples']),identity=x['identity'],conditions=x['capture'],limits=x['limits']+['Categories are explicit symbol-name attribution only; other_native retained; no inferred inline subroute cost','No optimization implemented or accepted'],evidence=x['evidence']);(M/'residual.json').write_text(json.dumps(y,indent=2));(O/'residual.json').write_text(json.dumps(y,indent=2));print(json.dumps(y['categories']),flush=True)
