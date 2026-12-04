"""Link an isolated Switch ELF, never an NRO, replacing only the bridge object."""
from pathlib import Path
import subprocess,shlex,json,hashlib,os
from certify import certify
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2825';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cmd=shlex.split((R/'out/t2643/run-link.sh').read_text().splitlines()[2])
old=str(R/'out/t2309-f3/sw_trampoline.o');new=str(O/'switch-pilot.o');assert cmd.count(old)==1
inputs={p:sha(p) for p in cmd if p.endswith(('.o','.a')) and Path(p).is_file()}
cmd=[new if x==old else x.replace('out/t2643/switch.map','out/t2825/switch.map').replace('out/t2643/switch.elf','out/t2825/switch.elf') for x in cmd]
with (O/'switch-link.log').open('w') as f:
 p=subprocess.run(cmd,env=dict(os.environ,DEVKITPRO='/opt/devkitpro'),stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,'Switch link failed; inspect switch-link.log'
assert all(sha(p)==h for p,h in inputs.items())
maps=(O/'switch.map').read_text();assert 'LOAD '+new in maps and 'LOAD '+old not in maps
closure,text=certify(O/'switch.elf');assert closure['status']=='PASS_SCALAR_CLOSED_CHAIN'
(O/'switch-candidate-closure.asm').write_text(text)
(O/'switch-candidate-closure.json').write_text(json.dumps(closure,indent=2)+'\n')
(O/'switch-link-receipt.json').write_text(json.dumps(dict(command=cmd,retained={p:h for p,h in inputs.items() if p!=old},replaced={old:new},bridge_sha256=sha(new),elf_sha256=sha(O/'switch.elf'),status='PARTIAL_DIAGNOSTIC',limits=['Inherited objects retained by hash, no full provenance; ELF only, no NRO or console run.']),indent=2)+'\n')
print('SWITCH_ELF_CLOSURE_PASS',flush=True)
