from pathlib import Path
import json,hashlib,struct,math,sys
W=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/v/masseffect/me1-sw2/out/t1198/time');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();S=struct.Struct('<16Q')
for name in ['d08','d09']:
 r=json.loads((W/name/'analysis.json').read_text());e=json.loads((W/name/'execution.json').read_text());assert r['gate_30_150'] and r['sealed'];assert sha(W/name/'t1198-guest')==e['binary_sha256']
 for v in r['losses'].values():
  assert not any(v[k] for k in ['reentrant','capacity','episode_table','commit_errors','scope_overflow','scope_mismatch','orphan_return','unbalanced_edges'])
 for p in (W/name/'device').glob('time-*.bin'):
  with p.open('rb') as f:
   h=S.unpack(f.read(128));assert h[1]==3;assert p.stat().st_size==128*(h[5]+1)
   for i in range(h[5]):assert S.unpack(f.read(128))[15]==i+1
 for window,v in r['windows'].items():
  assert v['coverage_reaches_end'];assert abs(sum(v['exclusive_wall_ms'].values())-v['wall_ms'])<.01
  assert v['frames']>0;assert 0<=v['loop_wall_fraction']<=1;assert v['episodes']['right_censored']==0;assert v['episodes']['left_censored']==0
  assert sum(x['complete'] for x in v['objects'].values())==v['episodes']['complete']
  if window=='warm':assert abs(v['cpu_ms']-v['principal_cpu_ms'])<v['boundary_cpu_uncertainty_ms']
 assert r['phase_evidence']['pm4_parse_errors']==0;assert r['phase_evidence']['sealed_pm4_draw_packets']=={'0x2d:4,2':150}
for name in ['r01','r03']:
 e=json.loads((W/name/'execution.json').read_text());assert e['binary_sha256']=='35262cc24ac6d87fe4972916b41828b26f89ed3a4a46c6411482938bf91e1337';assert sha(W/name/'t1198-guest')==e['binary_sha256']
for p in ['native-bridge-final.log','native-model-final.log']:assert 'PASS' in (W/p).read_text()
D=W/'delivery'
if D.exists():
 import re
 actual=(D/'build/code_139.s').read_text();original=(D/'original-code_139.s').read_text();restored=re.sub(r'    stp x29,x30,\[sp,#-16\]!\n    bl time_bridge_[123]\n    ldp x29,x30,\[sp\],#16\n','',actual)
 normalize=lambda s:'\n'.join(line for line in s.splitlines() if line.strip())
 assert normalize(restored)==normalize(original)
 for p in ['model/sanitizers-final/result.log','model/qemu-final/result.log','bridge/qemu.log']:assert 'PASS' in (D/p).read_text()
if (W/'receipt.json').exists():
 receipt=json.loads((W/'receipt.json').read_text())
 for relative,v in receipt['artifacts'].items():
  p=W/relative;assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],relative
c=json.loads((W/'conclusions.json').read_text());assert not c['gain_claim'] and not c['correction_authorized'];assert c['schema']==3
print('PASS final schemas, publication, zero losses, ABI/native models, exact controls, exclusive budgets, phases and censored episodes')
