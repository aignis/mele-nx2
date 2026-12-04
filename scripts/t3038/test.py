"""Local capture conservation plus independent blocking/border/overlap fixtures."""
from pathlib import Path
import json,hashlib,copy
from analyze import analyze,cpu_intervals
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3038';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((R/'out/t3039-v2/receipt.json').read_text());result=R/'out/t3039-v2/result.json';assert sha(result)=='e1328bca92f247cd347f4b497f796fd036da247fcc99a9cddd00fa19290791eb'
evidence=[]
for name in ['blocking','pair-0-known','failure','regression','crossframe','overflow']:
 pp=R/f'out/t3039-v2/{name}.profile.json';cp=R/f'out/t3039-v2/{name}.cpu.json';p=json.loads(pp.read_text());c=json.loads(cp.read_text());r=analyze(p,c,[(1,3)])
 assert r['source_totals']=={k:sum(f[k]for f in p['frames'])for k in r['source_totals']}
 assert sum(o['cpu_ticks']for o in c['observations'])<=sum(b['observed_cpu_ticks']for b in c['opcodes'])
 if not c['dropped_observation_records']:assert sum(o['cpu_ticks']for o in c['observations'])==sum(b['observed_cpu_ticks']for b in c['opcodes'])
 if name in ['failure','regression','crossframe','overflow']:assert r['sampling_estimates_suppressed']
 assert r['windows'][0]['measured_cp_cpu_ns'] is None
 (O/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n');evidence.append(dict(name=name,profile_sha256=sha(pp),cpu_sha256=sha(cp),source_totals=r['source_totals'],window=r['windows'][0]))
p=json.loads((R/'out/t3039-v2/blocking.profile.json').read_text());c=json.loads((R/'out/t3039-v2/blocking.cpu.json').read_text())
snapshots=[dict(frame=f,handle=1,frequency_hz=1000000000,cp_ticks=t,rc=0)for f,t in [(1,1000),(2,2000),(3,3000)]]
r=analyze(p,c,[(1,3)],snapshots);w=r['windows'][0];assert w['measured_cp_cpu_ns']==2000 and w['opcode_elapsed_ns']>30000000 and w['observed_packet_cpu_ns']<10000000
# Independent overlapping categories; both dimensions count the same100ns once.
p['rows']=[dict(frame=1,ticket=0,route=0,opcode=257,ns=100),dict(frame=1,ticket=1,route=0,opcode=257,ns=30),dict(frame=1,ticket=0,route=0,opcode=39,ns=20)]
w=analyze(p,c,[(1,3)])['windows'][0];assert (w['opcode_257_ns'],w['ticket_0_ns'],w['overlap_ns'],w['unattributed_union_ns'])==(130,120,100,150)
for change,reason in [(dict(handle=2),'handle_change'),(dict(rc=1),'read_failure'),(dict(cp_ticks=0),'regression_or_bad_border')]:
 s=copy.deepcopy(snapshots);s[1].update(change);v,x=cpu_intervals(s);assert reason in x;assert analyze(p,c,[(1,3)],s)['windows'][0]['measured_cp_cpu_ns'] is None
try:analyze(p,c,[(0,3)])
except ValueError:pass
else:raise AssertionError('first partial frame accepted')
r=dict(task='T3038',status='PASS_LOCAL_READER_WINDOWS',producer_receipt='bdc54a7ee2cea9895b2446e918ada6c45fdd41c7:metadata/tasks/T3039/receipt.json',producer_result_sha256=sha(result),local_capture_evidence=evidence,tests=['unchanged source counter totals','observed ticks conserved unless overflow declared','blocking wall remains distinct from packet CPU','separate synthetic aligned thread CPU brackets','first reading/failure/handle-change/tick-regression exclusions','opcode257 and ticket0 overlap counted once','no invented per-frame measured CPU'],limits=['No physical capture or NRO composition performed.','Local capture lacks frame-border CP ThreadTickCount readings: measured per-window CPU remains null.','Missing samples/overflow suppress per-opcode estimates; totals remain retained.'])
source=json.loads(result.read_text());r['whole_run_blocking_thread_cpu_ns']=source['blocking']['thread_cpu_ns'];r['whole_run_blocking_wall_ns']=source['blocking']['work_wall_ns']
r['unexplained_difference']='Whole-run CP thread CPU and three-frame resumed opcode elapsed time have different boundaries; no per-window reconciliation or attribution of residual without CP snapshots at the same borders.'
r['clock_contract']='T3039/T3037: CP role ThreadTickCount Total with measured frequency, calling-thread handle equality and no wall-clock fallback; native capture uses CLOCK_THREAD_CPUTIME_ID, not Horizon validation.'
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS 6 local captures, totals/ticks conservation, blocking, borders, reader failures and overlapping categories')
