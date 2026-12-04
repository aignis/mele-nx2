import subprocess,json,hashlib,time
from pathlib import Path
W=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t3324-clock');B.mkdir(parents=True,exist_ok=True);O=Path('/mnt/v/masseffect/me1-sw2/out/t3324');O.mkdir(exist_ok=True)
results=[]
for arch,cc,run in [('native','gcc',[]),('arm64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
 binary=B/arch;cmd=[cc,'-O2',str(W/'clock.c'),'-o',str(binary)];subprocess.run(cmd,check=True)
 p=subprocess.run(run+[str(binary)],capture_output=True,text=True,check=True,timeout=90);(O/(arch+'-clock.jsonl')).write_text(p.stdout);(O/(arch+'-first-mismatches.log')).write_text(p.stderr);results.append(dict(arch=arch,command=cmd,run=run+[str(binary)],rows=[json.loads(l)for l in p.stdout.splitlines()]))
(O/'clock-isolation.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256((W/'clock.c').read_bytes()).hexdigest(),results=results),indent=2));print(json.dumps(results,indent=2))

environment=dict(uname=subprocess.check_output(['uname','-a'],text=True),qemu=subprocess.check_output(['qemu-aarch64-static','--version'],text=True),clocksource=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text(),interpretation='CPU > outer CLOCK_MONOTONIC bound reproduced with no adapter, no producer and no QEMU (native x86_64), including direct kernel syscalls. This local WSL2 host exposes incompatible CPU/wall measurements; underlying kernel/hypervisor cause not isolated. QEMU-only limitation is disproved; no Horizon accreditation or validator relaxation follows.')
(O/'clock-environment.json').write_text(json.dumps(environment,indent=2))
