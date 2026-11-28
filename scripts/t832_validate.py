#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,sys,shlex
r=Path(__file__).resolve().parents[1];o=r/'out/t832';b=r/'runtime/switch/build-78-cfinv-ME1';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
e=Path('/home/icasula/e1-t832-cfinv78/out/t832/final/delivery.json');receipt=json.loads(e.read_text())
for p,h in receipt['evidence'].items():assert sha(p)==h
sys.path.insert(0,str(r/'scripts'))
from cpu_abi import require
require(shlex.split(Path(receipt['corpus_rsp']).read_text()))
rows=json.loads(Path(receipt['runtime_inputs']).read_text());assert len(rows)==59
for x in rows:assert sha(x['path'])==x['sha256']==sha(b/x['name'])
assert json.loads((o/'before-final.json').read_text())==json.loads((o/'after-final.json').read_text())
controls={}
for n in ['73-native-cache','74-pf','75b-indirect','76-hle','77-context']:
 p=Path('/home/icasula/nro-staging-20261127')/(n+'-ME1.nro');controls[str(p)]=sha(p)
(o/'contract.json').write_text(json.dumps(dict(runtime=rows,controls=controls,ABI='Exact70 runtime SHA256; 466 CPU2 corpus notes; no ABI3',base=receipt['base'],E1_tests_reused=receipt['tests'],E1_evidence=receipt['evidence']),indent=2))
with (o/'validate.log').open('w') as f:subprocess.run(['python3',str(r/'scripts/check_nro.py'),'/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a',str(b/'78-cfinv-ME1-nx2.elf'),str(r/'runtime/switch/78-cfinv-ME1.nro')],stdout=f,stderr=f,check=True)
with (o/'run-link.json').open('w') as f:subprocess.run(['python3',str(r/'scripts/t149_check_run_logs.py'),'--elf',str(b/'78-cfinv-ME1-nx2.elf')],stdout=f,check=True)
print('CHECK_NRO_RUN_LINK_ABI_PASS')
