"""Reproduce QEMU and optional native Thor validation; no FTP or game execution."""
from pathlib import Path
import argparse,subprocess,json,shutil,hashlib
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--build',required=True);p.add_argument('--thor',action='store_true');a=p.parse_args();B=Path(a.build).resolve();O=B/'tests';O.mkdir(exist_ok=False)
binary=B/'objects/linux/t1111-probe.elf'
with (O/'qemu.log').open('w') as f:v=subprocess.run(['/usr/bin/qemu-aarch64-static','-cpu','max',str(binary),str(B/'romfs/t1111'),str(O/'qemu-results'),'1'],stdout=f,stderr=subprocess.STDOUT,check=True)
with (O/'qemu-validation.json').open('w') as f:subprocess.run(['python3',str(R/'tests/t1111/validate_results.py'),str(O/'qemu-results')],stdout=f,check=True)
# Data corruption must be rejected before either implementation runs.
bad=O/'corrupt-data';shutil.copytree(B/'romfs/t1111',bad);f=bad/'tables.bin';raw=bytearray(f.read_bytes());raw[0]^=1;f.write_bytes(raw)
v=subprocess.run(['/usr/bin/qemu-aarch64-static','-cpu','max',str(binary),str(bad),str(O/'negative-results')],capture_output=True,text=True);(O/'negative.log').write_text(v.stdout+v.stderr)
assert v.returncode!=0 and 'FAIL reason=fixture_checksum' in v.stdout and 'RESULT PASS' not in v.stdout
if a.thor:
 adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
 def call(*args):return subprocess.check_output(adb+list(args),text=True)
 # The probe itself has no dependencies on the bank/game environment.
 active=call('shell','ps -A | grep -E "lift-host|t1111-probe" || true');assert not active.strip(),active
 name='t1111-'+B.name;remote='/data/local/tmp/me1-bank/'+name
 call('shell','mkdir '+remote)
 staging=Path('/mnt/v/masseffect/me1-sw2/out/t1111')/name;staging.mkdir(parents=True,exist_ok=False)
 shutil.copyfile(binary,staging/'t1111-probe');shutil.copytree(B/'romfs/t1111',staging/'data')
 win=subprocess.check_output(['wslpath','-w',str(staging)],text=True).strip();call('push',win+'/.',remote)
 command='cd '+remote+' && chmod 755 t1111-probe && ./t1111-probe data results 1'
 v=subprocess.run(adb+['shell',command],capture_output=True,text=True,timeout=90);(O/'thor.log').write_text(v.stdout+v.stderr);assert v.returncode==0,v.stdout
 dest=staging/'thor-results';win=subprocess.check_output(['wslpath','-w',str(dest)],text=True).strip();call('pull',remote+'/results',win)
 with (O/'thor-validation.json').open('w') as f:subprocess.run(['python3',str(R/'tests/t1111/validate_results.py'),str(dest)],stdout=f,check=True)
 shutil.copytree(dest,O/'thor-results')
(O/'test.json').write_text(json.dumps(dict(qemu='PASS',thor='PASS' if a.thor else 'NOT_RUN',negative='PASS corrupted fixture rejected',physical_switch='NOT_RUN',binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest()),indent=2));print('TEST_PASS',O,flush=True)
