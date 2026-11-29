import json,re,math,hashlib,statistics
from pathlib import Path
W=Path('/mnt/v/masseffect/me1-sw2/out/t976');p=json.loads((W/'preregistration.json').read_text());c=json.loads((W/'calibration.json').read_text());values=[]
assert len(c['runs'])==8 and c['identity_verified']
for name,row in zip(p['runs'],c['runs']):
 d=W/name/'device';text=(d/'startup.log').read_text();marks=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')]
 assert [int(m['flip']) for m in marks]==[30,150]
 for m in marks:
  raw=(d/('boundary'+m['flip']+'.main.stat')).read_text();fields=raw[raw.rindex(')')+2:].split()
  assert raw.split()[0]==m['tid']==m['pid'] and fields[19]==m['lifetime']
 assert marks[0]['lifetime']==marks[1]['lifetime'] and marks[0]['tid']==marks[1]['tid']
 value=(int(marks[1]['cpu_ns'])-int(marks[0]['cpu_ns']))/1e9
 assert value==row['cpu_seconds'] and row['functional'] and not row['errors'];values.append(value)
 assert 'T899_CAPTURE_SEALED' in text
ratios=[values[1]/values[0],values[2]/values[3],values[5]/values[4],values[6]/values[7]]
logs=[math.log(r) for r in ratios];mid=statistics.mean(logs);half=3.182446305*statistics.stdev(logs)/2
ci=[math.exp(mid-half),math.exp(mid+half)];noise=max([math.exp(abs(v))-1 for v in logs]+[math.exp(abs(math.log(v)))-1 for v in ci]);g=max(.15,3*noise)
assert c['cpu']['CI95']==ci and c['cpu']['noise']==noise and c['acceptance_threshold']==g
h=hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()
assert h==json.loads((W/'calibration-digest.json').read_text())['canonical_sha256']
for path,digest in p['pins'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
print('PASS: eight raw CPU/lifetime acquisitions, paired CI/N/G, frozen pins, canonical calibration digest')
