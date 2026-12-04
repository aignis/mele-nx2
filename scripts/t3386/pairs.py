from pathlib import Path
import subprocess,sys,json,time,statistics as st,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3386';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Orchestrator explicitly authorized Thor pairs while Switch and IME remain pending.
assert 'PASS actual ARM64' in (O/'bank-on.log').read_text()
A=O/'pair-0-off/analyze.py';scope={};exec(compile(A.read_text().split('if __name__')[0],str(A),'exec'),scope)
results=[]
for i in range(16):
 mode='on'if i%2 else 'off';d=O/('pair-'+str(i)+'-'+mode)
 if not (d/'result.json').exists():
  print('START',i,mode,flush=True)
  with (d/'run.stdout').open('w')as out,(d/'run.stderr').open('w')as err:p=subprocess.run([sys.executable,str(d/'run.py')],stdout=out,stderr=err)
  if p.returncode:
   (O/'pairs-status.json').write_text(json.dumps(dict(status='STOPPED_FUNCTIONAL_GATE',run=i,error=(d/'run.stderr').read_text()[-2000:])));raise RuntimeError('functional gate '+str(i))
 assert json.loads((d/'result.json').read_text())['failure']is None
 by={x['label']:x for x in map(json.loads,(d/'snapshots.jsonl').read_text().splitlines())};row=scope['delta'](by['window-1-start'],by['window-1-end']);row.update(mode=mode,run=i,variant=by['window-1-end']['variant']);assert row['variant']['native_enabled']==0
 if mode=='on':assert by['window-1-end']['variant']['lift_draw_priority_turns']>by['window-1-start']['variant']['lift_draw_priority_turns'] and row['variant']['lift_draw_priority_matches']>0
 results.append(row)
 (O/'windows.json').write_text(json.dumps(results,indent=2));print('DONE',i,row['submitflip_s'],row['cpu_ms_frame']['main'],flush=True)
def stats(v):
 med=st.median(v);return dict(mean=st.mean(v),median=med,sd=st.stdev(v),mad=st.median(abs(x-med)for x in v),minimum=min(v),maximum=max(v))
summary={}
for name,fn in [('main_ms_frame',lambda r:r['cpu_ms_frame']['main']),('submitflip_s',lambda r:r['submitflip_s'])]:
 off=[fn(r)for r in results if r['mode']=='off'];on=[fn(r)for r in results if r['mode']=='on'];paired=[100*(b/a-1)for a,b in zip(off,on)];summary[name]=dict(off=stats(off),on=stats(on),paired=paired,paired_stats=stats(paired))
(O/'pairs-status.json').write_text(json.dumps(dict(status='COMPLETE_EIGHT_PAIRS',summary=summary,base='F4-V1+T2592',native_threads=0,cooperative_claim=True,limits=['Both modes use cooperative fibers; CPU/main includes all guest fibers on their common host thread.','No physical Switch performance claim.']),indent=2));print('COMPLETE_EIGHT_PAIRS',json.dumps(summary),flush=True)
