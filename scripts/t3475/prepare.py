"""Prepare three exact NRO invocations with the same T3468 CPU shim/runner."""
import json,hashlib,shutil,shlex
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3475';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
e=load(R/'out/t3468/recipe.json');tests=load(R/'out/t3468/tests.json');assert tests['status']=='PASS_EFFECTIVE_HOST_AND_ARM64_SVC'
loader=R/'out/t2130-qemu/loader/src/hosrun';qemu=Path('/usr/bin/qemu-aarch64-static');lib=R/'out/t3468/libhos_cpu.so'
for p,h in [(loader,e['loader_sha256']),(qemu,e['qemu_sha256']),(lib,e['library_sha256'])]:assert sha(p)==h
seed=R/'out/t3471/sdmc';rows=[]
for label,task,name,digest in [('control','t3264','T3264-OFF-ME1.nro','92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f'),('blackbox','t3439','T3439-N3.3-BLACKBOX-ME1.nro','8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712'),('diagnostic','t3457','T3457-JOINT-ME1.nro','24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809')]:
 n=R/'out'/task/name;assert sha(n)==digest
 d=O/label;d.mkdir(exist_ok=True);sd=d/'sdmc';(sd/'me1').mkdir(parents=True,exist_ok=True);(sd/'switch').mkdir(exist_ok=True)
 for name2 in ['guest_image.bin','ME1']:
  dest=sd/'me1'/name2;source=seed/'me1'/name2
  if not dest.exists():dest.symlink_to(source,target_is_directory=source.is_dir())
 shutil.copytree(seed/'me1/savedata',sd/'me1/savedata',dirs_exist_ok=True);shutil.copyfile(seed/'me1/overlay.cfg',sd/'me1/overlay.cfg');shutil.copyfile(seed/'switch/me1-r0v3.cfg',sd/'switch/me1-r0v3.cfg')
 env=dict(HOS_CPU_CORES='6',LD_LIBRARY_PATH=str(lib.parent),HOS_LOG_LEVEL='trace',HOS_INPUT_SCRIPT=str(R/'out/t3471/input.txt'),HOS_ARGV='sdmc:/switch/'+name)
 cmd=['timeout','--signal=TERM','--kill-after=5s','240s',str(qemu),'-L','/usr/aarch64-linux-gnu']
 for k,v in env.items():cmd+=['-E',k+'='+v]
 cmd += [str(loader),'--sdmc',str(sd),str(n)]
 row=dict(label=label,nro=str(n),nro_sha256=digest,build=n.read_bytes()[64:80].hex(),selection_sha256=sha(R/'out'/task/'link-selection.json'),command=cmd,cwd=str(d),environment=env,executed=False)
 (d/'run-command.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(str(d))+'\nexec '+shlex.join(cmd)+' > qemu.log 2>&1\n');rows.append(row)
inputs=[dict(path=str(p),sha256=sha(p))for p in [loader,qemu,lib,R/'out/t3468/recipe.json',R/'out/t3468/tests.json',R/'out/t3471/input.txt',R/'out/t3471/invocation.json']]
(O/'invocations.json').write_text(json.dumps(dict(task='T3475',status='PREPARED',inputs=inputs,runs=rows,affinity_prerequisite='T3468 native+ARM64 SVC evidence, whole NRO affinity still to observe',graphics_dependency='T3464/T3467 compatible graphics unaccredited',limits=['Same shared isolated T3471 asset tree; separate save/config/run trees. Asset writes would limit comparison.','HID marker attempted on real input, not fabricated; no scripted exit.','Timeout external 240 seconds plus 5 seconds kill grace; no PASS from rc=0 or timeout.']),indent=2));print('PREPARED three exact commands; common T3468 shim',e['library_sha256'])
