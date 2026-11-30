from pathlib import Path
import json,re,struct,collections,math
R=Path(__file__).resolve().parents[3];W=Path('/mnt/v/masseffect/me1-sw2/out/t1205/utility')
def kv(s):return {k:int(v,16) if k=='fn' else int(v) for k,v in re.findall(r'([a-z_]+)=([0-9a-f]+)',s)}
def analyze(name):
 D=W/name/'device';s=(D/'startup.log').read_text(errors='replace');meta=kv((D/'sampler.txt').read_text().splitlines()[0]);tid=int(re.search(r'PF_PRINCIPAL tid=(\d+)',s)[1]);bound={}
 for l in s.splitlines():
  if l.startswith('T976_BOUNDARY'):d=kv(l);bound[d['flip']]=d
 flips=[kv(l) for l in s.splitlines() if l.startswith('PF_FLIP')];h=struct.unpack_from('<4Q',(D/'samples.bin').read_bytes());rows=list(struct.iter_unpack('<9Q',(D/'samples.bin').read_bytes()[32:]));assert h[0]==0x31324650 and h[1]==72 and h[2]==len(rows) and h[3]==meta['lost']
 result=dict(principal_tid=tid,meta=meta,actual_hz=meta['ticks']*1e9/(meta['end']-meta['start']),record_count=len(rows),global_counts=dict(collections.Counter(str(x[6]) for x in rows)),global_unidentified_busy=sum(x[6]==64 and x[1]==0 for x in rows),buffer_full_seconds=(meta['full']-meta['start'])/1e9 if meta['full'] else None,buffer_not_full_lower_bound_s=(meta['end']-meta['start'])/1e9 if not meta['full'] else None,unknown_first=[l for l in (D/'sampler.txt').read_text().splitlines()[1:]],windows={})
 # /proc schedstat snapshots give per-thread actual on-CPU time; uptime and reads are sequential.
 snaps=[]
 for b in (D/'tasks.log').read_text().split('SNAP ')[1:]:
  lines=b.splitlines();w=float(lines[1].split()[0])*1e9;cpu={};total=0
  for i,l in enumerate(lines):
   m=re.match(r'(\d+) \(',l)
   if m and i+1<len(lines) and re.fullmatch(r'\d+ \d+ \d+',lines[i+1]):cpu[int(m[1])]=int(lines[i+1].split()[0]);total+=cpu[int(m[1])]
  if tid in cpu:snaps.append((w,cpu[tid],total))
 if (D/'cpu.bin').exists():snaps=[(x[0],x[1],x[2]) for x in struct.iter_unpack('<4Q',(D/'cpu.bin').read_bytes())]
 def interp(w,col):
  for a,b in zip(snaps,snaps[1:]):
   if a[0]<=w<=b[0]:return a[col]+(b[col]-a[col])*(w-a[0])/(b[0]-a[0]),(b[0]-a[0])/1e9
  return None,None
 if 30 in bound and 150 in bound:
  b,e=bound[30],bound[150];result['windows']['30to150']=dict(start=b['wall_ns'],end=e['wall_ns'],flips=120,principal_cpu_ms_per_flip=(e['cpu_ns']-b['cpu_ns'])/120e6,wall_ms_per_flip=(e['wall_ns']-b['wall_ns'])/120e6,process_cpu_ms_per_flip=(e['process_ns']-b['process_ns'])/120e6,source='exact principal boundary clocks')
 if 150 in bound:
  start=bound[150]['wall_ns'];end=start+30000000000;n=sum(start<=x['w']<end for x in flips);a,ae=interp(start,1);b,be=interp(end,1);pa,_=interp(start,2);pb,_=interp(end,2)
  result['windows']['post30s']=dict(start=start,end=end,flips=n,principal_cpu_ms_per_flip=(b-a)/n/1e6 if a is not None and b is not None else None,wall_ms_per_flip=30000/n,process_cpu_ms_per_flip=(pb-pa)/n/1e6 if pa is not None and pb is not None else None,source=('interpolated principal and process CPU clocks from sampler' if (D/'cpu.bin').exists() else 'interpolated /proc schedstat; process sum excludes retired threads'),max_snapshot_bracket_s=max(x for x in [ae,be] if x is not None))
 for win in result['windows'].values():
  rr=[x for x in rows if win['start']<=x[0]<win['end']];main=[x for x in rr if x[1]==tid];cnt=collections.Counter(str(x[6]) for x in main);func=collections.Counter(hex(x[4]) for x in main if x[6]==1)
  win.update(samples_main=len(main),coverage_main=dict(cnt),valid_main=cnt['1'],unknown_main=sum(v for k,v in cnt.items() if int(k) not in [1,32,64,128]),pending_main=cnt['256'],busy_main=cnt['64'],unidentified_busy=sum(x[6]==64 and not x[1] for x in rr),valid_functions=dict(func),actual_principal_valid_hz=cnt['1']*1e9/(win['end']-win['start']),minimum_one_sample_fraction=1/len(main) if main else None)
 result['phase']=dict(sealed_capture='T899_CAPTURE_SEALED' in s,submits=sum('"kind":"submit"' in l for l in (D/'capture.journal').read_text().splitlines()),scene_3D='not accredited')
 return result
out={}
for name in ['original2','off1','on1','on100','shim1','filtered100','helper100','callback100','callback1','depth512']:
 if (W/name/'device/sampler.txt').exists():out[name]=analyze(name)
for n,d in out.items():print(n,'Hz',round(d['actual_hz'],3),'records',d['record_count'],'losses',d['meta']['lost'],'valid',{k:v['valid_main'] for k,v in d['windows'].items()})
(W/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
