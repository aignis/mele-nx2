#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path(__file__).resolve().parents[1];o=r/'out/t80';b=r/'runtime/switch/build-80-cpu-combined-ME1'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
contract=json.loads((o/'contract.json').read_text())
for p,h in contract['controls'].items():assert sha(p)==h
assert json.loads((o/'before-final.json').read_text())==json.loads((o/'after-final.json').read_text())
assert 'RESULT: PASS' in (o/'validate.log').read_text()
assert json.loads((o/'qemu-full/summary.json').read_text())['status']=='PASS'
assert not json.loads((o/'isa.json').read_text())['prohibited']
cmd=['python3',str(r/'scripts/t149_check_run_logs.py'),'--elf',str(b/'80-cpu-combined-ME1-nx2.elf')]
with (o/'run-link.json').open('w') as f:subprocess.run(cmd,stdout=f,check=True)
stage=Path('/home/icasula/nro-staging-20261127');nro=stage/'80-cpu-combined-ME1.nro'
shutil.copy2(r/'runtime/switch/80-cpu-combined-ME1.nro',nro)
symbols=stage/'80-cpu-combined-ME1-symbols';symbols.mkdir(exist_ok=True)
sym={}
for p in [b/'80-cpu-combined-ME1-nx2.elf',b/'80-cpu-combined-ME1.map']:
 target=symbols/p.name;shutil.copy2(p,target);sym[str(target)]={'sha256':sha(target),'bytes':target.stat().st_size}
data=nro.read_bytes()
d=dict(task='T80/80CPU',base='3e9e0ba68012b6058c02e7ce074ce2d8174004e4',applied='bdb1b2b6f55110f89e587ef8ac770818624becd8',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),branch='e2/t80-nro77',path=str(nro),bytes=len(data),sha256=sha(nro),build_id=data[0x40:0x50].hex(),symbols=sym,contract=contract,QEMU=json.loads((o/'qemu-full/summary.json').read_text()),ISA=json.loads((o/'isa.json').read_text()),check_nro='PASS complete ELF/NRO/library and 481 ABI3 inputs',run_link='PASS',objects_unchanged_during_link=59,E1_receipt='/home/icasula/e1-t80-cpu-conjunto/out/t80/final/delivery.json',FTP=False,physical_validation=False,review='PENDING single complete review',included=[74,'75b',76,77,78,79],excluded=[73],limitations=['QEMU B1 VC mock: no Horizon/GPU/audio physical validation','E1 reentry/unit banks reused without rerunning'])
d['evidence_sha256']={str(p):sha(p) for p in o.glob('*.json') if p.name!='delivery.json'}
(o/'delivery.json').write_text(json.dumps(d,indent=2))
(stage/'80-cpu-combined-ME1.receipt.json').write_text(json.dumps(d,indent=2))
print('SEALED',len(data),d['sha256'],d['build_id'])
