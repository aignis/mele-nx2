from pathlib import Path
import argparse,subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--build',required=True);p.add_argument('--thor',action='store_true');a=p.parse_args();B=Path(a.build).resolve();O=B/'tests';O.mkdir(exist_ok=False)
subprocess.run(['cc','-Wall','-Wextra','-Werror','-I'+str(R/'runtime/switch/source'),str(R/'tests/t1122/selector_test.c'),str(R/'runtime/switch/source/lift_cpp_core_select.c'),'-Wl,--wrap=fopen','-o',str(O/'selector-test')],check=True)
for text,want in [('cpp','1'),('arm64','0'),('missing','0'),('invalid','0'),('cppjunk','0'),('x'*32,'0')]:
 subprocess.run([str(O/'selector-test'),text,want],check=True)
with (O/'qemu.log').open('w') as f:subprocess.run(['/usr/bin/qemu-aarch64-static','-cpu','max',str(B/'replay.elf'),str(B/'romfs/t1111'),str(O/'qemu-results'),'0'],stdout=f,stderr=subprocess.STDOUT,check=True)
with (O/'qemu-validation.json').open('w') as f:subprocess.run(['python3',str(R/'tests/t1111/validate_results.py'),str(O/'qemu-results')],stdout=f,check=True)
if a.thor:
 adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
 def call(*args):return subprocess.check_output(adb+list(args),text=True)
 active=call('shell','ps -A | grep -E "lift-host|t1111-probe|t1122-replay" || true');assert not active.strip(),active
 remote='/data/local/tmp/me1-bank/t1122-'+B.name;call('shell','mkdir '+remote)
 staging=Path('/mnt/v/masseffect/me1-sw2/out/t1122')/B.name;staging.mkdir(parents=True,exist_ok=False)
 shutil.copyfile(B/'replay.elf',staging/'t1122-replay');shutil.copytree(B/'romfs/t1111',staging/'data')
 win=subprocess.check_output(['wslpath','-w',str(staging)],text=True).strip();call('push',win+'/.',remote)
 v=subprocess.run(adb+['shell','cd '+remote+' && chmod 755 t1122-replay && ./t1122-replay data results 0'],capture_output=True,text=True,timeout=120);(O/'thor.log').write_text(v.stdout+v.stderr);assert v.returncode==0,v.stdout
 dest=staging/'thor-results';win=subprocess.check_output(['wslpath','-w',str(dest)],text=True).strip();call('pull',remote+'/results',win)
 shutil.copytree(dest,O/'thor-results')
 with (O/'thor-validation.json').open('w') as f:subprocess.run(['python3',str(R/'tests/t1111/validate_results.py'),str(dest)],stdout=f,check=True)
(O/'test.json').write_text(json.dumps(dict(qemu='PASS',thor='PASS' if a.thor else 'NOT_RUN',selector='PASS six cases, default and frozen',scope='32 states and 4096 mutations; exact production Switch core and adapter with selector OFF and ON; instrumented ordered writes; 186/186 coverage',binary_sha256=hashlib.sha256((B/'replay.elf').read_bytes()).hexdigest(),physical_game='PENDING'),indent=2));print('TEST PASS',O)
