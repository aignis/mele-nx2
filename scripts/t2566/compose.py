"""Clean F4 composition reusing only the approved T2538 renderer archive."""
from pathlib import Path
import json,hashlib,subprocess,shlex,os,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2566-owners';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
save=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
r=read(W/'metadata/tasks/T2560/recipe.json');base=R/'out/t2438-f4-switch';old=R/r['reference'];new=R/r['candidate']
for k in ['reference','candidate']:assert sha(R/r[k])==r[k+'_sha256']
for row in r['objects']['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 receipt=read(row['receipt']);assert receipt['object']['sha256']==row['sha256']
# Preserve every F4 command argument and expand its immutable corpus response.
b=read(base/'identity.json');selected=b['selected']['switch'].copy();cmd=[v for t in b['commands']['switch']for v in (shlex.split(Path(t[1:]).read_text())if t.startswith('@')else [t])]
for p,h in selected.items():assert sha(p)==h
assert str(old) in selected;del selected[str(old)];selected[str(new)]=sha(new)
cmd=[str(new)if x==str(old)else x for x in cmd]
assert not any(Path(x).name in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']for x in cmd)
cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
assert {x for x in cmd if x.endswith(('.o','.a'))}==set(selected)
os.environ.update(read(base/'link-command.json')['env'])
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
assert not (O/'switch.elf').exists()
save(O/'identity.json',dict(task='T2566',selected={'switch':selected},commands={'switch':cmd},replaced_archive=str(old),replacement_archive=str(new),baseline='506238816c9fae32768354fa0b1a5591f562cff0',no_R0_or_C=True))
def run(c,n):
 with (O/n).open('w')as f:subprocess.run(list(map(str,c)),cwd=O,check=True,stdout=f,stderr=subprocess.STDOUT)
run(cmd,'link.log')
loads={x[5:].strip()for x in (O/'switch.map').read_text().splitlines()if x.startswith('LOAD ')};assert set(selected)<=loads and str(old)not in loads
for row in r['objects']['objects']:assert str(new)+'('+row['member']+')'in (O/'switch.map').read_text()
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-22-owners-ME1.nro','--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'F4-22-owners-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h
# Reuse exact tested ARM bank, without recompilation or duplicate host tests.
q=read(W/'metadata/tasks/T2538/qemu.json');bank=R/'out/t2538/bank/bank-arm64';assert sha(bank)==q['elf_sha256']
run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',bank],'qemu.log')
save(O/'qemu.json',dict(status='PASS_QEMU_ARM64_CONTROLLED_CP',binary_sha256=sha(bank),reference='metadata/tasks/T2538/qemu.json',reference_sha256=sha(W/'metadata/tasks/T2538/qemu.json'),log_sha256=sha(O/'qemu.log'),limits='Controlled PM4 CP bank; no physical renderer execution'))
save(O/'verification.json',dict(task='T2566',status='LINK_CHECK_NRO_QEMU_PASS_REVIEW_ISA_PENDING',check_nro='PASS_STRUCTURAL',artifacts={'switch':{n:sha(O/n)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-22-owners-ME1.nro']}},archive_sha256=sha(new),inherited_provenance='Conserved by hash; not globally reaccredited',no_R0_or_C=True))
print('LINK_CHECK_NRO_QEMU_PASS',sha(O/'F4-22-owners-ME1.nro'),sha(O/'switch-nx2.elf'),(O/'F4-22-owners-ME1.nro').stat().st_size,flush=True)
