"""Verify isolated delta and collected evidence; deliberately never issues R0 PASS."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3352';G=['git','--git-dir='+str(R/'.git')];ref='refs/heads/entrega/3352-resource-wait';base='506238816c9fae32768354fa0b1a5591f562cff0'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
changed=subprocess.check_output(G+['diff','--name-only',base,ref,'--','renderer','runtime'],text=True).splitlines();assert changed==['renderer/base133/layers/01/backend.cpp']
for p in ['bank.json','worker-bank.json']:assert json.loads((O/'owners'/p).read_text())['status']=='PASS'
objects=json.loads((O/'objects.json').read_text());assert {x['enabled']for x in objects['objects']}=={0,1}
for x in objects['objects']:
 assert sha(x['path'])==x['sha256'];assert sha(x['receipt'])==x['receipt_sha256']
 rec=json.loads(Path(x['receipt']).read_text());assert rec['compile_returncode']==0
 assert all(v['git_blob_sha256']==v['sha256_before']==v['sha256_after']for v in rec['sources']+rec['headers'])
receipt=dict(task='T3352',commit=objects['commit'],base=base,status='PREPARED_R0_REQUIRED_NOT_CORRECTNESS_ACCEPTED',switch='T3352_PRESENT_TICKET_ONLY',default=0,objects=objects['objects'],banks={p:sha(O/'owners'/p)for p in ['bank.json','worker-bank.json']},preserved=['wait_pending and owner retirement','synchronous run_on_gpu callbacks','slot scheduler ticks','t488 one-image/EOP_FINISH fallback','cache/readback and teardown waits'],pending=['real-resource R0 control and candidate','identical image including CE/indirect and other queues','F4-22 reproduction','dirty/cache cold/hot validation on candidate','final NRO QEMU/check_nro/ISA/review'],gain_claim=False)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'])
