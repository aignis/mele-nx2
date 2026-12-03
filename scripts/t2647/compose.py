from pathlib import Path
import json,hashlib,subprocess,shlex,os,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2647';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w')as f:subprocess.run(list(map(str,c)),cwd=O,check=True,stdout=f,stderr=subprocess.STDOUT)
recipe=R/'out/t2641/link-recipe.json';r=read(recipe);assert sha(recipe)=='5873acc9ea010222e7df26fefa1cd177e0ac374e254ae67df183d85f3478edad'
cmd=r['commands']['switch'];selected=r['selected']['switch'];lines=(R/'out/t2641/run-link.sh').read_text().splitlines();assert shlex.split(lines[-1])==cmd
base=read(R/'out/t2611/identity.json')['selected']['switch'];replacement=r['archive_replacement'];expected=base.copy();del expected[replacement['old']];expected[replacement['new']]=replacement['new_sha256'];assert expected==selected
assert sha(replacement['new'])=='654eb801c565f1a9ab59130a998dcad84c7acf6198137cb9b192e2c6123a04f2'
driver=str(R/'out/121-memory-recovery-prepared/driver/lib/libouncevk.a');assert selected[driver]==sha(driver)=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
for p,h in selected.items():assert sha(p)==h
assert sha(R/'out/t2611/F4-R1-ME1.nro')=='2c450e4e66fbb70e74878c3a1f0c313a7cdc5e2fc74f1f5323f944556789f769'
a=read(R/'out/t2641/archive.json');changed=[x['member']for x in a['members']if x['original_sha256']!=x['new_sha256']];assert changed==['src__video_core__amdgpu__liverpool.cpp.o']
cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
os.environ.update(r['env']);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
save('identity.json',dict(task='T2647',commands={'switch':cmd},selected={'switch':selected},relocated={},reference='out/t2611/identity.json',reference_sha256=sha(R/'out/t2611/identity.json'),recipe_sha256=sha(recipe),only_changed_member=changed,driver_sha256=sha(driver),replacement=replacement))
assert not (O/'switch.elf').exists();run(cmd,'link.log')
loads={x[5:].strip()for x in (O/'switch.map').read_text().splitlines()if x.startswith('LOAD ')};assert set(selected)<=loads and replacement['old']not in loads
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
nacp=O/'F4.nacp';shutil.copy2(R/'out/t2611/F4.nacp',nacp)
run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-R1-corrected-ME1.nro','--nacp='+str(nacp)],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'F4-R1-corrected-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h
save('verification.json',dict(task='T2647',status='LINK_CHECK_NRO_PASS_QEMU_ISA_REVIEW_PENDING',artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-R1-corrected-ME1.nro']},identity_sha256=sha(O/'identity.json'),provenance='Inherited inputs conserved by hash, no global source-to-object PASS'))
print(json.dumps(read(O/'verification.json')),flush=True)
