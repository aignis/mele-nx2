"""Summarize only already completed F2/F4 pairs; never launches a benchmark."""
from pathlib import Path
import hashlib,json,statistics,math
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3535';O.mkdir(exist_ok=True);B=R/'out/t3512'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def evidence(p):return dict(path=str(p),sha256=sha(p))
plan=load(B/'pair-plan.json')['plan'];windows=[];missing=[]
for row in plan:
 d=B/row['directory']
 if not (d/'results.json').exists() or not (d/'result.json').exists():missing.append(row);continue
 result=load(d/'result.json');assert result['failure'] is None
 assert result['binary']['sha256']==row['sha256']
 manifest=load(d/'thor-manifest.json');p=Path(manifest['binary']['path'].replace('/mnt/v/','V:/'));assert sha(p)==row['sha256']
 measurement=load(d/'results.json');assert len(measurement['windows'])==1
 w=measurement['windows'][0];assert w['seconds']>=60 and w['flips']>0
 windows.append(dict(**row,cpu_ms_publication=w['cpu_ms_frame']['main'],flips=w['flips'],seconds=w['seconds'],measurement=evidence(d/'results.json'),closure=evidence(d/'result.json')))
pairs=[]
for i in range(8):
 a=[w for w in windows if w['pair']==i+1]
 if len(a)!=2:continue
 off=next(w for w in a if w['mode']=='off');on=next(w for w in a if w['mode']=='on')
 delta=on['cpu_ms_publication']-off['cpu_ms_publication']
 pairs.append(dict(pair=i+1,off_ms=off['cpu_ms_publication'],on_ms=on['cpu_ms_publication'],candidate_minus_control_ms=delta,percent=delta/off['cpu_ms_publication']*100))
assert len(pairs)==3
ms=[p['candidate_minus_control_ms'] for p in pairs];pc=[p['percent'] for p in pairs]
def summary(v):
 mean=statistics.mean(v);margin=4.302652729911275*statistics.stdev(v)/math.sqrt(3)
 return dict(mean=mean,CI95=[mean-margin,mean+margin])
for name,status in [('equivalence.json','PASS_IDENTICAL_FULL_RUNTIME_QEMU'),('abi-equivalence.json','PASS_IDENTICAL_EXECUTED_ABI_CONTRACTS')]:assert load(B/name)['status']==status
control=statistics.mean(p['off_ms'] for p in pairs)
r=dict(task='T3535',decision='PARK_NO_ACCREDITED_GAIN_DO_NOT_COMPOSE',candidate_commit='1ca84e5b39456616cccd8bebbba3587e7f676ed2',candidate_elf=evidence(B/'thor.elf'),control_elf=evidence(R/'out/t3074/thor.elf'),route='hle_dispatch_body: switch(operation) only after me1_math_dispatch_op; eight runs preserve first-match and duplicate ordering',completed_windows=windows,complete_pairs=pairs,incomplete_or_unstarted=missing,supervisor=evidence(B/'supervisor.json'),supervisor_observation='Stale RUNNING leg 7 since 10:50:29 UTC; no local chain/run Python process observed; leg 7 lacks closure/results. No relaunch or retry.',paired_candidate_minus_control_ms=summary(ms),paired_candidate_minus_control_percent=summary(pc),prior_hypothetical_saving_percent=[0.28,0.70],prior_hypothetical_saving_ms_at_measured_control=[control*.0028,control*.007],correction=[evidence(B/n) for n in ['equivalence.json','abi-equivalence.json','build.json','link-receipt.json']],limits=['Only 3 of 8 planned pairs complete; exploratory interval with Student t df=2, no completed planned gate claimed.','Fourth candidate window excluded from paired estimates because its control is incomplete.','Thor CPU principal ms/SubmitFlip publication on CPU bank; no Switch performance, renderer or new-frame equivalence.','DVFS observed rather than fixed; broad CI does not disprove possible gain.','NROs untouched; no composition recommended without accredited benefit.','No further CPU run indispensable to park a below-1-percent hypothesis under #880; preserve interrupted attempt.'])
(O/'evaluation.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(decision=r['decision'],pairs=len(pairs),ms=r['paired_candidate_minus_control_ms'],percent=r['paired_candidate_minus_control_percent'],prior_ms=r['prior_hypothetical_saving_ms_at_measured_control'])))
