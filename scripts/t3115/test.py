from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3115');O.mkdir(exist_ok=True);B=Path('/home/icasula/e2-build-t3115');B.mkdir(exist_ok=True)
base=['-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3115/fixture.c'),str(W/'runtime/switch/source/lift_calibration.c')]
commands={}
for mode,cc in [('native','gcc'),('qemu','aarch64-linux-gnu-gcc')]:
 binary=B/mode;cmd=[cc]+base+['-o',str(binary)];
 if mode=='native':cmd[1:1]=['-fsanitize=address,undefined','-g']
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 run=[str(binary)] if mode=='native' else ['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(binary)]
 p=subprocess.run(run,capture_output=True,text=True);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 rows=[json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')];assert len(rows)==6 and [r['reason'] for r in rows]==['','property_type','property_owner','property_offset','property_offset','property_owner'];(O/'calibration-diagnostics.jsonl').write_text('\n'.join(json.dumps(r) for r in rows)+'\n');commands[mode]=dict(compile=cmd,run=run,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',base='bbbfe8c349a37b3c50b6989e9a97e4d6a2b49655',commands=commands,scope='Synthetic inherited reflection graph, production bounded reader and JSON formatter; native ASan/UBSan and AArch64 Cortex-A53 QEMU; no physical calibration claim',sources={p:hashlib.sha256((W/p).read_bytes()).hexdigest() for p in ['runtime/switch/source/lift_calibration.c','runtime/switch/source/lift_calibration.h','runtime/switch/source/lift_calibration_switch.c','scripts/t3115/fixture.c']}),indent=2));print('PASS native sanitizers + QEMU; inherited property and first type/owner/offset rejections')
