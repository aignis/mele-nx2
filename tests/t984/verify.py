import json,hashlib,subprocess,re,statistics,math
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t984')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for name in ['CONTRACT.txt','run.py','conditions.c','semaphores.c']:
 assert (R/'tests/t981'/name).read_bytes()==subprocess.check_output(['git','-C',str(R),'show','d8d0201a:tests/t981/'+name])
for kind in ['control','candidate']:
 t=json.loads((R/('out/t984/tests-'+kind)/'receipt.json').read_text());assert t['status']=='PASS' and len(t['runs'])==6
b=json.loads((R/'out/t984/build.json').read_text());assert b['objects_replaced']==1 and b['objects_unchanged']==516
assert sha(R/'runtime/bare/libc_shims.c')==b['source_sha256']
assert sha('/home/icasula/e1-t976-thor-calibration/out/t976/capture.o')==b['observer_object_sha256']
for path,h in b['objects_pinned'].items():assert sha(path)==h
if (W/'candidate.json').exists():
 p=json.loads((W/'preregistration.json').read_text());c=json.loads((W/'candidate.json').read_text());values=[]
 assert len(c['runs'])==16 and c['identity_verified']
 for expected,row in zip(p['runs'],c['runs']):
  d=W/expected['name']/'device';t=(d/'startup.log').read_text();marks=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in t.splitlines() if l.startswith('T976_BOUNDARY ')]
  assert [int(x['flip']) for x in marks]==[30,150]
  assert marks[0]['tid']==marks[1]['tid']==marks[0]['pid']
  for m in marks:
   raw=(d/('boundary'+m['flip']+'.main.stat')).read_text();f=raw[raw.rindex(')')+2:].split();assert raw.split()[0]==m['tid'] and f[19]==m['lifetime']
  assert marks[0]['lifetime']==marks[1]['lifetime']
  cpu=(int(marks[1]['cpu_ns'])-int(marks[0]['cpu_ns']))/1e9;assert row['functional'] and not row['errors'] and cpu==row['cpu_seconds'];values.append(cpu)
 ratios=[values[2*i+1]/values[2*i] if i%2==0 else values[2*i]/values[2*i+1] for i in range(8)];logs=list(map(math.log,ratios));mid=statistics.mean(logs);half=2.364624252*statistics.stdev(logs)/math.sqrt(8);ci=[math.exp(mid-half),math.exp(mid+half)]
 decision=json.loads((W/'decision.json').read_text());assert ci==decision['candidate']['CI95']
 assert decision['native_selected']==(ci[1]<=.85 and math.exp(mid)<=.85)
 for path,h in p['pins'].items():assert sha(path)==h
 print('PASS: 16 exact-boundary CPU/lifetime samples, immutable policy, independent CI and selection decision')
print('PASS: T981 byte identity, all 12 regression executions, 517 input objects, frozen observer')
