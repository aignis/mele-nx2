#!/usr/bin/env python3
"""Read-only historical regression; no rebuilding or relinking."""
from pathlib import Path
import subprocess,sys,json,hashlib,tempfile
from unittest.mock import patch
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'scripts'))
import runtime_config as gate
out=r/'out/t872';out.mkdir(parents=True,exist_ok=True);results=[]
for root,name,expected in [('e2-t735-nro70-audio-observable','70-audio-observable',0),('e2-t823-nro77','77-context',1),('e2-t80-nro80','80-cpu-combined',1)]:
 elf=Path('/home/icasula')/root/'runtime/switch'/('build-'+name+'-ME1')/(name+'-ME1-nx2.elf')
 for checker in ['check_nro.py','t149_check_run_logs.py']:
  cmd=['python3',str(r/'scripts'/checker),*(['--elf'] if checker.startswith('t149') else []),str(elf)]
  x=subprocess.run(cmd,capture_output=True,text=True);text=x.stdout+x.stderr;(out/(name+'-'+checker+'.log')).write_text(text)
  assert (x.returncode!=0)==bool(expected),(cmd,text)
  if expected:
   assert 'CONFIG_SIX_CORE me1_thread_metadata' in text and 'CONFIG_SIX_CORE me1_native_main_start' in text and 'CONFIG_HLE lift_patch_imports' in text,text
   if checker=='check_nro.py':assert 'PASS  cpu-abi' in text,text
  results.append(dict(candidate=name,checker=checker,rc=x.returncode,status='expected rejection' if expected else 'accepted',elf=str(elf),elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest()))
# Authorization is scoped to both fingerprints and never overrides missing six-core.
profile=json.loads(gate.PROFILE.read_text());fake=[(0,0xd65f03c0,'ret')];newfp=gate.hle_fingerprint(fake)
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'allow.json';p.write_text(json.dumps(dict(reference_hle_fingerprint=profile['hle_fingerprint'],candidate_hle_fingerprint=newfp,authorization='test-only explicit change')))
 def dis(elf,name):return fake if name=='lift_patch_imports' else [(0,0x94000000,'bl 0 <svcSetThreadCoreMask>')]
 with patch.object(gate,'disassemble',side_effect=dis):
  assert gate.inspect('fake')['status']=='FAIL';assert gate.inspect('fake',p)['status']=='PASS'
  data=json.loads(p.read_text());data['candidate_hle_fingerprint']='wrong';p.write_text(json.dumps(data));assert gate.inspect('fake',p)['status']=='FAIL'
 p.write_text(json.dumps(dict(reference_hle_fingerprint=profile['hle_fingerprint'],candidate_hle_fingerprint=newfp,authorization='test')))
 with patch.object(gate,'disassemble',return_value=fake):assert any('CONFIG_SIX_CORE' in e for e in gate.inspect('fake',p)['errors'])
(out/'results.json').write_text(json.dumps(dict(status='PASS',historical=results,authorization_tests=4,positives77b80b='pending T871'),indent=2));print('T872_PASS 6 historical CLI checks; 4 authorization cases')
