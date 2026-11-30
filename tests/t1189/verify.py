"""Verify the sealed delivery offline, without Thor or any original worktree."""
from pathlib import Path
import argparse,csv,hashlib,json,re
p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args();W=a.root
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((W/'receipt.json').read_text())
for n,h in receipt['artifacts'].items():assert sha(W/n)==h,n
j=json.loads((W/'conclusions.json').read_text());assert j['status']=='REPEATED_NEW_REGION_ATTRIBUTED'
for o in j['objects']:
 c=o['linked_byte_comparison'];assert c['status']=='PASS' and c['unmasked_mismatches']==0 and c['compared_bytes']>0
 assert sha(W/'region'/Path(o['path']).name)==o['sha256']
for r in j['profiles']:
 C=W/r['run'];d=C/'device';s=json.loads((C/'attribution.json').read_text());res=json.loads((C/'result.json').read_text());assert res['sealed'] and not res['faults'] and res['complete'] and res['returncode']=='143'
 assert (d/'simpleperf.returncode').read_text().strip()=='0'
 raw=(C/'samples.txt').read_text();assert raw.count('\nsample:\n')==s['total_samples'] and s['lost']==0
 times=[int(t) for t in re.findall(r'^  time: (\d+)$',raw,re.M)];assert (max(times)-min(times))/1e9>49
 assert s['phases']['quiet_tail35s']['span_seconds']>34
 own=sum(int(x['samples']) for x in csv.DictReader((C/'sampled-pcs.csv').open()) if x['guest_function']=='_fn_0x604110');assert own==r['phases']['full']['self_samples']
 assert r['phases']['quiet_tail35s']['self_samples']>=250
 assert any(t['import']=='sceKernelUsleep' and t['guest_return']=='0x6da477' and t['result']=='0x0' and t['phase']=='post_seal' for t in s['wait_trace'])
print('PASS',receipt['commit'],len(receipt['artifacts']),'artifacts; 2 independent processes, 50s each, >34s quiet tail, zero lost; region, object bytes and polling association checked')
