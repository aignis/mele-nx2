"""Clean owners link; replace only the attested flip objects and backend member."""
from pathlib import Path
import hashlib, json, os, shlex, shutil, subprocess

W=Path(__file__).resolve().parents[2]
P=Path('/mnt/v/masseffect/me1-sw2'); O=P/'out/t2595'; F=O/'final'
F.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
objects=read(O/'objects.json')
assert objects['source_commit']==subprocess.check_output(['git','--git-dir='+str(P/'.git'),'rev-parse','entrega/2600-f4-22-flip'],text=True).strip()
base=read(P/'out/t2567-final-owners/identity.json')
selected=base['selected']['switch'].copy(); cmd=base['commands']['switch'].copy()
for p,h in selected.items():assert sha(p)==h,p
replacements={}
for row in objects['objects']:
    assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
    if row['member']=='backend.cpp.o':
        old=P/'out/t2567-final/libvideocore-t2567.a'; new=O/'libvideocore-t2595.a'
        assert not new.exists()
        shutil.copyfile(old,new)
        subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(new),row['path']],check=True)
        replacements[str(old)]=str(new)
    else:
        matches=[p for p in selected if Path(p).name==row['member']]
        assert len(matches)==1,matches
        replacements[matches[0]]=row['path']
for old,new in replacements.items():
    assert old in selected
    del selected[old];selected[new]=sha(new)
cmd=[replacements.get(x,x) for x in cmd]
cmd[cmd.index('-o')+1]=str(F/'switch.elf')
cmd=[('-Wl,-Map,'+str(F/'switch.map') if x.startswith('-Wl,-Map,') else x)for x in cmd]
assert set(x for x in cmd if x.endswith(('.o','.a')))==set(selected)
os.environ.update(read(P/'out/t2438-f4-switch/link-command.json')['env'])
(F/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
assert not (F/'switch.elf').exists()
identity=dict(task='T2595',source_commit=objects['source_commit'],selected={'switch':selected},commands={'switch':cmd},replacements=replacements,baseline='a338290a',objects=objects['objects'])
(F/'identity.json').write_text(json.dumps(identity,indent=2))
def run(c,n):
    with (F/n).open('w')as f:subprocess.run(list(map(str,c)),cwd=F,check=True,stdout=f,stderr=subprocess.STDOUT)
run(cmd,'link.log')
loads={x[5:].strip()for x in (F/'switch.map').read_text().splitlines()if x.startswith('LOAD ')}
assert set(selected)<=loads and not set(replacements)&loads
run(['python3',W/'scripts/patch_replay_libgcc.py',F/'switch.elf',F/'switch-nx2.elf'],'patch.log')
nro=F/'F4-22-flip-ME1.nro'
run(['/opt/devkitpro/tools/bin/elf2nro',F/'switch-nx2.elf',nro,'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',nro,F/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h,p
(F/'verification.json').write_text(json.dumps(dict(task='T2595',status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',check_nro='PASS_STRUCTURAL',artifacts={'switch':{n:sha(F/n)for n in ['switch.elf','switch-nx2.elf','switch.map',nro.name]}},inherited_provenance='Preserved by hash from owners; no global reaccreditation'),indent=2))
print('LINK_CHECK_NRO_PASS',sha(nro),nro.stat().st_size,flush=True)
