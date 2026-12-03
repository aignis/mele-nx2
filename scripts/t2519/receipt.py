"""Bind exact T2519 artifacts, preflight and unchanged E1 ARM fixture execution."""
from pathlib import Path
import hashlib,json,shutil,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2519-ticket22';W=Path(__file__).resolve().parents[2]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=read(O/'verification.json');q=read(R/'out/t2519-qemu/qemu.json');p=read(O/'preflight.json')
assert q['status']=='PASS_ARM_FUNCTIONAL' and q['fixture_modified']==False
assert q['source_sha256']==sha(R/'out/t2517/bank/candidate-bank.cpp')
assert p['object_sha256']==v['E1_object_sha256']==sha(R/'out/t2517/backend.cpp.o')
assert p['forced_wait'] and p['diagnostic_slot']==2
rows=read(O/'archive-proof.json')['members'];assert len(rows)==187
assert sum(x['old_sha256']!=x['new_sha256'] for x in rows)==1
baseline=read(R/'out/t2513-coherent22/switch/identity.json')['selected']['switch'];selected=read(O/'switch/identity.json')['selected']['switch']
old={k:v for k,v in baseline.items() if not k.endswith('libvideocore-22.a')};new={k:v for k,v in selected.items() if not k.endswith('libvideocore-22.a')};assert old==new
artifacts={str(x.relative_to(R)):{'sha256':sha(x),'bytes':x.stat().st_size} for x in (O/'switch').iterdir() if x.suffix in ('.elf','.nro')}
v.update(status='PASS_LINK_CHECK_NRO_QEMU',artifacts_exact=artifacts,unchanged_inputs_vs_T2513=len(new),qemu_sha256=sha(R/'out/t2519-qemu/qemu.json'),recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes={d:shutil.disk_usage(d).free for d in ['C:/','V:/']},ftp=False,review='PENDING',isa='PENDING',provenance_scope='New backend compiler receipt verified; inherited inputs conserved by hash, source-to-object not newly accredited',performance_claim=False)
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
m=W/'metadata/tasks/T2519';m.mkdir(parents=True,exist_ok=True)
for src,name in [(O/'verification.json','receipt.json'),(O/'preflight.json','preflight.json'),(R/'out/t2519-qemu/qemu.json','qemu.json')]:shutil.copyfile(src,m/name)
print(json.dumps(artifacts,indent=2))
