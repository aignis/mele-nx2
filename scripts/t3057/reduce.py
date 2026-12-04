"""Rank all main-thread self samples, preserving unknown and wait denominators."""
from pathlib import Path
import json,csv,re,hashlib,collections
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3057';S=R/'out/t2772'
identity=json.loads((O/'identity.json').read_text());capture=json.loads((O/'capture.json').read_text());assert len(capture['windows'])==3
ns={l.split()[-1]:int(l.split()[0],16) for l in (S/'native-symbols.txt').read_text().splitlines() if len(l.split())>=3}
counts=collections.Counter();totals=[];tids=set();evidence={};coverage=[]
for w in capture['windows']:
 a,b=w['begin'],w['end']
 assert b['host_monotonic']-a['host_monotonic']>=60
 for key in ['pid','world','logical_map','controller','pawn','transform_hex']:
  assert a['witness'][key]==b['witness'][key]==capture['windows'][0]['begin']['witness'][key]
 assert a['witness']['status']==b['witness']['status']=='PASS_TYPED_RESTORATION'
 assert w['tid']==w['pid']==a['witness']['pid']
 assert b['counters']['vo_flips']>a['counters']['vo_flips']

for i in range(1,4):
 text=(O/f'window-{i}.csv').read_text();total=0
 for c in csv.reader(text.splitlines()):
  if len(c)<5:continue
  try:period,n,tid=int(c[0]),int(c[1]),int(c[2])
  except ValueError:continue
  tids.add(tid);symbol=c[4].strip();m=re.fullmatch(r'L_fn_(0x[0-9a-f]+)_loc_0x[0-9a-f]+',symbol)
  if m:
   parent='_fn_'+m[1];assert ns[parent]<=ns[symbol];symbol=parent
  counts[c[3].strip(),symbol]+=n;total+=n
 assert total==int(re.search(r'^Samples: (\d+)',text,re.M)[1])
 raw=(O/f'window-{i}.samples').read_text()
 assert raw.count('\nsample:\n')==total
 times=list(map(int,re.findall(r'^  time: (\d+)',raw,re.M)))
 assert len(times)==total and times==sorted(times)
 assert set(map(int,re.findall(r'^  thread_id: (\d+)',raw,re.M)))=={capture['windows'][i-1]['tid']}
 coverage.append(dict(window=i,first_ns=times[0],last_ns=times[-1],sample_span_seconds=(times[-1]-times[0])/1e9,max_sample_gap_seconds=max(b-a for a,b in zip(times,times[1:]))/1e9))
 assert 'Samples lost: 0.' in (O/f'window-{i}.stderr').read_text()
 totals.append(total)
 for ext in ['csv','perf','samples','stderr']:
  p=O/f'window-{i}.{ext}';evidence[str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
assert tids=={capture['windows'][0]['tid']}
total=sum(totals);rows=[dict(symbol=s,dso=d,samples=n,percent_all_main_samples=100*n/total) for (d,s),n in counts.most_common()]
unknown=sum(x['samples'] for x in rows if '[unknown]' in x['symbol'] or x['symbol'].startswith('0x') or not x['symbol'])
assert len(rows)>=50
result=dict(task='T3057',status='PASS_THREE_STABLE_WINDOWS',identity=identity,tid=next(iter(tids)),event='cpu-clock:u',frequency=99,windows=capture['windows'],sample_coverage=coverage,window_samples=totals,total_samples=total,unknown_samples=unknown,unknown_percent=100*unknown/total,top50=rows[:50],evidence=evidence,limits=['Self instruction PCs; all main-thread sample denominator including waits and unknown','Native labels folded into ELF function entry; no inclusive attribution','Three windows are separate 60s recordings; boundary observations sequential','Linux CPU bank, renderer absent; no Switch timings or full hardware scene equivalence'])
(O/'profile.json').write_text(json.dumps(result,indent=2))
with (O/'top50.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['rank','symbol','samples','percent_all_main_samples','dso']);w.writerows((i,x['symbol'],x['samples'],x['percent_all_main_samples'],x['dso']) for i,x in enumerate(rows[:50],1))
print('PASS',total,totals,'unknown',unknown,flush=True)
