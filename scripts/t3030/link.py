"""Link standalone T3030 using the exact OunceVK archive configured for the me-nx fork."""
from pathlib import Path
import json,subprocess,hashlib,os,shlex
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3030';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2500:])
base=json.loads((R/'out/t2745/t2731/identity.json').read_text());driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');expected='7e2643ffa1db263cae45ae3d3568fbab40e6ecd25838351035a622f1b583d15e';assert sha(driver)==expected
repl={str(R/'out/t2731/main.o'):str(O/'main.o'),str(R/'out/t2731/drv0.o'):str(O/'drv0.o'),str(R/'out/t2602/driver/lib/libouncevk.a'):str(driver)}
for p,h in base['selected'].items():assert sha(p)==h,p
cmd=[repl.get(x,x)for x in base['command']];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env']);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
run(cmd,'link.log')
loads=[l[5:].strip()for l in (O/'switch.map').read_text().splitlines()if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'];assert str(driver)in loads
identity=dict(task='T3030',command=cmd,selected={p:sha(p)for p in loads},driver_sha256=expected,driver=str(driver),base='out/t2745/t2731/identity.json',coverage='PARTIAL_DIAGNOSTIC inherited inputs preserved by hash')
(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
run(['/opt/devkitpro/tools/bin/nacptool','--create','T3030 GPU Scale','ReXGlue / Xenia / E2','0.1',O/'probe.nacp'],'nacp.log')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'T3030-gpu-scale.nro','--nacp='+str(O/'probe.nacp')],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'T3030-gpu-scale.nro',O/'switch-nx2.elf'],'check_nro.log')
artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [O/'switch.elf',O/'switch-nx2.elf',O/'switch.map',O/'T3030-gpu-scale.nro']}
(O/'verification.json').write_text(json.dumps(dict(task='T3030',status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts=artifacts,driver_sha256=expected),indent=2)+'\n');print('PASS LINK CHECK_NRO',artifacts['T3030-gpu-scale.nro'])
