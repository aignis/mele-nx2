"""Reanalyse the preserved read-only capture, without contacting Thor."""
from pathlib import Path
import hashlib, json, struct, sys

p=Path(sys.argv[1])
result=json.loads((p/'result.json').read_text())
raw=json.loads((p/'raw.json').read_text())
assert hashlib.sha256((p/'raw.json').read_bytes()).hexdigest()==result['raw_sha256']
reads={stage['label']:{int(r['host'],16):bytes.fromhex(r['hex']) for r in stage['reads']} for stage in raw}
base=int(result['arena'],16)
u64=lambda b,o=0:struct.unpack_from('<Q',b,o)[0]
def guest(v):
    assert 0<v<2**32 and v%8==0
    return base+v
observed=[]
for i,row in zip((8,9,15),result['slots']):
    host=0x1216f6f0+i*263744+1472
    before=reads['slots-before'][host]
    after=reads['slots-after'][host]
    for off,size in ((0,16),(48,12),(112,8)):
        assert before[off:off+size]==after[off:off+size]
    assert u64(before)==row['fn']==0x16446c0
    assert u64(before,48)==row['generation']
    assert int.from_bytes(before[56:60],'little')==row['state']==2
    arg=u64(before,8)
    runnable=u64(reads['arguments'][guest(arg)],16)
    vt=u64(reads['runnables'][guest(runnable)])
    run=u64(reads['vtables'][guest(vt)],8)
    assert (arg,runnable,vt,run)==tuple(row[k] for k in ('arg','runnable','vtable','run'))
    observed.append((i,runnable,vt,run))
    print(f'slot={i} generation={row["generation"]} arg={arg:#x} runnable={runnable:#x} vtable={vt:#x} Run={run:#x}')
render=u64(reads['globals'][guest(0x2747808)])
assert u64(reads['globals'][guest(0x2780618)])==result['slots'][2]['arg']
assert reads['globals'][guest(0x2747780)][0]==1
vt=u64(reads['global-render-runnable'][guest(render)])
run=u64(reads['global-render-vtable'][guest(vt)],8)
assert vt==0x2274ad0 and run==0x8fd680
assert [i for i,r,v,f in observed if (r,v,f)==(render,vt,run)]==[15]
assert result['witness_before']['transform_hex']==result['witness_after']['transform_hex']
assert result['witness_after']['monotonic']-result['witness_before']['monotonic']>=30
print('PASS_DYNAMIC_RENDER_IDENTITY; generation stable; three globals corroborate slot15')
