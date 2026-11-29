"""E2 recipe: run from integration/me1. No upload, activation or game linkage."""
from pathlib import Path
import argparse,subprocess,os,json,hashlib
p=argparse.ArgumentParser();p.add_argument('--package',required=True);p.add_argument('--output',required=True);a=p.parse_args()
assert Path.cwd().parts[-2:]==('integration','me1'),'compose from integration/me1'
P=Path(a.package).resolve();O=Path(a.output).resolve();assert O.is_relative_to(Path.cwd().resolve())
r=json.loads((P/'receipt.json').read_text())
for name,h in r['artifacts'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h,name
O.mkdir(parents=True,exist_ok=False);env=dict(os.environ,DEVKITPRO='/opt/devkitpro');dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
commands=[
 [dk+'g++','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-specs=/opt/devkitpro/libounce/switch.specs',str(P/'switch/main.o'),str(P/'switch/libt1111_probe.a'),'-Wl,-Map='+str(O/'t1111.map'),'-L/opt/devkitpro/libounce/lib','-lnx','-o',str(O/'t1111.elf')],
 ['/opt/devkitpro/tools/bin/nacptool','--create','ME1 C++ probe T1111','me1-sw2','1.0',str(O/'t1111.nacp')],
 ['/opt/devkitpro/tools/bin/elf2nro',str(O/'t1111.elf'),str(O/'t1111.nro'),'--nacp='+str(O/'t1111.nacp'),'--romfsdir='+str(P/'romfs')],
 ['python3',str(P/'check_nro.py'),str(O/'t1111.elf'),str(O/'t1111.nro'),'--title','ME1 C++ probe T1111','--author','me1-sw2','--version','1.0']]
for command in commands:
 with (O/'compose.log').open('a') as f:subprocess.run(command,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'compose.json').write_text(json.dumps(dict(commands=commands,nro_sha256=hashlib.sha256((O/'t1111.nro').read_bytes()).hexdigest(),physical='PENDING: launch isolated NRO and retrieve sdmc:/me1/probes/t1111-run-NNNNN after 600-second soak',deployed=False),indent=2))
print('COMPOSE_PASS',O/'t1111.nro')
