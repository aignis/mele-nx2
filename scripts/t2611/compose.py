from pathlib import Path
import hashlib,json,subprocess,shlex,os,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2611';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w')as f:subprocess.run(list(map(str,c)),cwd=O,check=True,stdout=f,stderr=subprocess.STDOUT)
base=R/'out/t2438-f4-switch';b=read(base/'identity.json');selected=b['selected']['switch'].copy()
cmd=[v for t in b['commands']['switch'] for v in (shlex.split(Path(t[1:]).read_text())if t.startswith('@')else [t])]
driver=str(R/'out/121-memory-recovery-prepared/driver/lib/libouncevk.a');assert sha(driver)=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
selected[driver]=sha(driver);cmd=[driver if x=='-lvulkan' else x for x in cmd];cmd[cmd.index(driver)+1:cmd.index(driver)+1]=['-lstdc++','-lm']
old=str(R/'out/t2181-f2/libvideocore-f2.a');new=str(R/'out/t2611/libvideocore-t2611.a')
assert old in selected
for p,h in selected.items():assert sha(p)==h,(p,h)
del selected[old];selected[new]=sha(new);cmd=[new if x==old else x for x in cmd]
# Preserve transient inherited inputs in persistent task storage before linking.
relocated={}
for p in list(selected):
 if not p.startswith('/mnt/v/'):
  dest=O/'inputs'/selected[p]/Path(p).name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
  assert sha(dest)==selected[p];relocated[p]=str(dest);selected[str(dest)]=selected.pop(p)
cmd=[relocated.get(x,x)for x in cmd];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
assert {x for x in cmd if x.endswith(('.o','.a'))}==set(selected)
os.environ.update(read(base/'link-command.json')['env'])
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
save('identity.json',dict(task='T2611',base='506238816c9fae32768354fa0b1a5591f562cff0',base_identity_sha256=sha(base/'identity.json'),selected={'switch':selected},commands={'switch':cmd},replaced={old:sha(old)},replacement={new:sha(new)},relocated=relocated,only_semantic_delta='R1 bindings/BucketEntry/intrusive image-sampler LRU with bounded lazy pools and occupancy counters; exact F4 runtime/driver/corpus unchanged'))
assert not (O/'switch.elf').exists()
run(cmd,'link.log')
loads={x[5:].strip()for x in (O/'switch.map').read_text().splitlines()if x.startswith('LOAD ')};assert set(selected)<=loads and old not in loads
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
nacp=O/'F4.nacp';shutil.copy2('/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp',nacp)
run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-R1-ME1.nro','--nacp='+str(nacp)],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'F4-R1-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h
save('verification.json',dict(task='T2611',status='LINK_CHECK_NRO_PASS_QEMU_ISA_REVIEW_PENDING',artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-R1-ME1.nro']},identity_sha256=sha(O/'identity.json'),provenance='Inherited inputs conserved by hash, no global source-to-object PASS'))
print(json.dumps(read(O/'verification.json')),flush=True)
