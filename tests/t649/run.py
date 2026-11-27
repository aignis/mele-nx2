#!/usr/bin/env python3
"""Production config I/O, with Horizon no-replace rename and SD commit model.
Process interruptions retain visible files; power-loss cases restore the last
successful device commit. This models the transaction, not arbitrary FAT damage.
"""
from pathlib import Path
import subprocess,tempfile,json,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t649';out.mkdir(parents=True,exist_ok=True)
results={}
for arch,cc,flags,runner in [('host','cc',[],[]),('aarch64','aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
 binary=out/('recovery-'+arch)
 subprocess.run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror',*flags,str(r/'tests/t649/recovery.c'),'-o',str(binary)],check=True)
 with tempfile.TemporaryDirectory(prefix='t649-') as tmp:
  logpath=out/('matrix-'+arch+'.log')
  with logpath.open('w') as log:
   p=subprocess.run([*runner,str(binary),tmp],stdout=subprocess.PIPE,stderr=log,text=True)
  print(arch,p.stdout,end='');p.check_returncode()
  log=logpath.read_text()
  for stage in ['commit_old','commit_new','commit_rollback','rollback_remove','publish','verify_new','sync_tmp','backup_primary','retire_backup','write_tmp','flush_tmp','close_tmp']:
   assert 'stage='+stage+' ' in log,stage
  assert 'errno=5 rc=0x12345678' in log
  results[arch]={'result':'PASS','summary':p.stdout.strip(),'sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}
subprocess.run(['cc','-std=c11','-D_GNU_SOURCE','-O2','-Wall','-Wextra','-Werror',str(r/'tests/t470_overlay_core_test.c'),str(r/'runtime/switch/source/lift_overlay.c'),'-o',str(out/'overlay-regression')],check=True)
subprocess.run([str(out/'overlay-regression')],check=True)
(out/'matrix.json').write_text(json.dumps(results,indent=2)+'\n')
