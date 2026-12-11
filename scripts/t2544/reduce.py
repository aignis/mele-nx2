"""Reduce simpleperf self PC samples; retain all-sample denominator."""
from pathlib import Path
import csv,json,re,hashlib
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2544-thor-selfcpu');M=W/'metadata/tasks/T2544'
text=(O/'self-report.csv').read_text();rows=[]
for line in text.splitlines():
 c=next(csv.reader([line]));
 if len(c)<5:continue
 try:period=int(c[0].strip());samples=int(c[1].strip());tid=int(c[2].strip())
 except ValueError:continue
 rows.append(dict(period=period,samples=samples,tid=tid,dso=c[3].strip(),symbol=c[4].strip()))
assert rows,'No recognized self report rows'
tid=json.loads((O/'capture.json').read_text())['tid'];assert all(x['tid']==tid for x in rows)
total=sum(x['samples'] for x in rows);assert total>0
assert total==int(re.search(r'^Samples: (\d+)',text,re.M)[1])
assert (O/'pc-samples.txt').read_text().count('\nsample:\n')==total
assert 'Samples lost: 0.' in (O/'perf.stderr').read_text()
# Fold native local labels into their verified native ELF function entry.
ns={line.split()[-1]:int(line.split()[0],16) for line in (O/'native-symbols.txt').read_text().splitlines() if len(line.split())>=3}
merged={};folded=0
for x in rows:
 m=re.fullmatch(r'L_fn_(0x[0-9a-f]+)_loc_0x[0-9a-f]+',x['symbol'])
 if m:
  parent='_fn_'+m[1];assert parent in ns and x['symbol'] in ns and ns[parent]<=ns[x['symbol']]
  x['symbol']=parent;folded+=1
 key=(x['dso'],x['symbol'])
 if key not in merged:merged[key]=dict(x,samples=0,period=0)
 merged[key]['samples']+=x['samples'];merged[key]['period']+=x['period']
rows=list(merged.values())
unknown=[];waits=[];active=[]
for x in rows:
 x['percent_all_thread_samples']=100*x['samples']/total
 if '[unknown]' in x['symbol'] or x['symbol'].startswith('0x') or not x['symbol']:unknown.append(x)
 elif re.search(r'(^|_)(futex|nanosleep|clock_nanosleep|pthread_cond_wait|pthread_cond_timedwait|pthread_join|epoll_wait|poll|ppoll|sched_yield|me1_time_yield)(_|$)',x['symbol']):waits.append(x)
 else:active.append(x)
active.sort(key=lambda x:-x['samples']);assert len(active)>=50,('Fewer than 50 resolved active symbols',len(active))
result=dict(task='T2544',status='PASS_SELF_PC_PROFILE',event='cpu-clock:u',frequency=99,seconds=185,tid=tid,total_thread_samples=total,folded_native_label_rows=folded,resolved_active_functions=len(active),top50=active[:50],unknown=unknown,excluded_waits=waits,unknown_samples=sum(x['samples'] for x in unknown),excluded_wait_samples=sum(x['samples'] for x in waits),loss_report=(O/'perf.stderr').read_text(),capture={k:v for k,v in json.loads((O/'capture.json').read_text()).items() if k!='start'},identity=json.loads((M/'identity.json').read_text()),evidence={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['selfcpu.perf','self-report.csv','pc-samples.txt','maps-before.txt','native-symbols.txt','snapshots.jsonl','perf.stderr']},limits=['Self instruction PC samples only; no callchain inclusive attribution','Native L_fn local labels folded into verified _fn native ELF entry; no guest address conversion','Native addresses use exact native F4 ELF; guest labels never used as native address ranges','Percentages over all recorded samples of this one thread, including waits/unknown; not wall time or Switch CPU','Known wait wrapper symbols excluded from ranking; spinning samples inside generic code cannot be identified as blocked time','Scope Linux CPU bank, not renderer or physical FPS'])
(M/'profile.json').write_text(json.dumps(result,indent=2)+'\n')
with (M/'top50.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['rank','symbol','samples','percent_all_thread_samples','native_dso']);w.writerows((i,x['symbol'],x['samples'],x['percent_all_thread_samples'],x['dso']) for i,x in enumerate(active[:50],1))
print('TOP50_PASS',total,'unknown',result['unknown_samples'],'waits',result['excluded_wait_samples'])
