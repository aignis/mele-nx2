"""Reuse actual T3150 QEMU output and existing #834 synthetic fixtures."""
import json,re,subprocess,sys
from pathlib import Path
import analyze as a
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3152';W=Path(__file__).resolve().parents[2]
q=R/'out/t3150/qemu.log';pairs={}
for line in q.read_text().splitlines():
    if 'generation=' not in line:continue
    f={k:int(v) for k,v in re.findall(r'(generation|present_id|frames|state|F_ns)=(\d+)',line)};pairs[line.split()[0]]=f
for name in ('N','order1','pause-after-End-before-publication'):
    assert (pairs[name]['generation'],pairs[name]['present_id'],pairs[name]['frames'],pairs[name]['state'],pairs[name]['F_ns'])==(1,1,1,1,100)
for name in ('order2','interrupted-before-publication'):
    assert (pairs[name]['generation'],pairs[name]['present_id'],pairs[name]['frames'],pairs[name]['state'],pairs[name]['F_ns'])==(1,2,2,1,200)
for name in ('unpublished-reject','gap-reject','loss-reject','loss-sticky-reject'):
    f=pairs[name]
    try:a.endpoint(dict(present_generation=f['generation'],present_id=f['present_id'],frames=f['frames'],present_snapshot_state=f['state']))
    except ValueError:pass
    else:raise AssertionError(name)
assert pairs['new-generation-endpoint']['generation']!=pairs['order2']['generation']
subprocess.run([sys.executable,str(W/'scripts/t3087/test.py'),str(O/'coherent-fixture')],check=True)
run=O/'coherent-fixture/control';log=run/'t8-telemetry.log';original=log.read_text()
text='\n'.join(line+(f' present_generation=1 present_id={int(re.search(r"seq=(\d+)",line).group(1))*100} present_snapshot_state=1' if 'SAMPLER seq=' in line else '') for line in original.splitlines())+'\n'
log.write_text(text);r=a.recorded(run,O/'coherent-result.json');assert r['eligible'],r
(O/'coherent-result.json').write_text(json.dumps(r,indent=2)+'\n')
for label,bad in [('generation',text.replace('present_generation=1 present_id=800','present_generation=2 present_id=800')),('ID',text.replace('present_id=800 ','present_id=801 ')),('state',text.replace('present_id=800 present_snapshot_state=1','present_id=800 present_snapshot_state=4')),('cadence',text.replace('tick=40000 ','tick=42001 '))]:
    log.write_text(bad)
    try:result=a.recorded(run,O/'negative.json')
    except (ValueError,AssertionError,KeyError):continue
    assert not result['eligible'],label
log.write_text(text)
physical=R/'out/t3138/collection/T3103/e57d2b49311cbb5aaa5ff791ed3bed73/c3c114ea1399d82df1d8b70ac0f4d38c'
try:r=a.recorded(physical,O/'physical-final.json')
except (ValueError,AssertionError,KeyError) as e:r=dict(eligible=False,reasons=[str(e)])
assert not r['eligible'];(O/'physical-final.json').write_text(json.dumps(r,indent=2)+'\n')
(O/'final-tests.json').write_text(json.dumps(dict(pass_all=True,producer=a.PRODUCER,qemu_log_sha256=a.m.digest(q),orders=['N/N','N+1/N+1'],synthetic834=True,physical_t3138_rejected=True,trace_generation_limitation=True),indent=2)+'\n')
print('PASS T3150 actual QEMU orders, #834 fixture, generation/ID/state/cadence rejection and physical T3138 rejection')

