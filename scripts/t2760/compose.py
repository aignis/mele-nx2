from pathlib import Path
import hashlib,json,subprocess,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2760';O.mkdir(exist_ok=True);F=O/'inputs';F.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];pin='ed998905c36d247f1493672285308a901796c195';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-1800:]);return p.stdout
pinned=subprocess.check_output(G+['show',pin+':metadata/tasks/T2736/composition.json']);(O/'composition.pinned.json').write_bytes(pinned);m=json.loads(pinned);assert m['source_commit']=='4f24f9fb271aae7539153882e0a60f7cb537c613'
rows=m['replace_renderer_members']+m['extra_direct_link_objects'];frozen=[]
for row in rows:
 receipt=subprocess.check_output(G+['show',pin+':metadata/tasks/T2736/'+row['receipt']]);assert hashlib.sha256(receipt).hexdigest()==row['receipt_sha256'];(F/row['receipt']).write_bytes(receipt)
 source=R/row['path'];assert sha(source)==row['sha256'];dest=F/row['member'];shutil.copy2(source,dest);assert sha(dest)==row['sha256'];frozen.append(dict(row,path=str(dest),receipt_path=str(F/row['receipt'])))
base=read(R/'out/t2643/identity.json');selected=base['selected']['switch'].copy();old=next(p for p in selected if p.endswith('/libvideocore-f2.a'));assert sha(old)==selected[old]
base_members=subprocess.check_output([AR,'t',old],text=True).splitlines();assert len(base_members)==len(set(base_members))==187
lib=O/'libvideocore-t2760.a';shutil.copy2(old,lib);run([AR,'r',lib,*[str(F/r['member'])for r in m['replace_renderer_members']]],'archive.log');members=subprocess.check_output([AR,'t',str(lib)],text=True).splitlines();assert members==base_members;changed={r['member']:r['sha256']for r in m['replace_renderer_members']};equivalence=[]
for name in members:
 a=subprocess.check_output([AR,'p',old,name]);b=subprocess.check_output([AR,'p',str(lib),name]);ha=hashlib.sha256(a).hexdigest();hb=hashlib.sha256(b).hexdigest();assert hb==changed.get(name,ha),name;equivalence.append(dict(member=name,base=ha,selected=hb,replaced=name in changed))
assert sum(not r['replaced']for r in equivalence)==185;assert 'r0v3_capture.o'not in members
for p,h in selected.items():assert sha(p)==h,p
cmd=[str(lib)if p==old else p for p in base['commands']['switch']];collector=F/'r0v3_capture.o';cmd.insert(1,str(collector));cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if p.startswith('-Wl,-Map,')else p)for p in cmd]
del selected[old];selected[str(lib)]=sha(lib);selected[str(collector)]=sha(collector)
identity=dict(task='T2760',composition_pin=pin,source_commit=m['source_commit'],integration_base='90b1dd196a560dcaccd907b855c8181f405d6925',manifest_sha256=hashlib.sha256(pinned).hexdigest(),selected=selected,command=cmd,frozen=frozen,archive_members=equivalence,collector_direct=True,coverage='PARTIAL_DIAGNOSTIC; inherited inputs conserved by hash, not globally source-object accredited')
(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env']);run(cmd,'link.log');print('LINK PASS',flush=True)
lines=(O/'switch.map').read_text().splitlines();loads={l[5:].strip()for l in lines if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'};assert set(selected)<=loads;assert old not in loads and str(collector)in loads;assert '50bc8981'not in json.dumps(identity)
identity['loads']={p:sha(p)for p in loads};(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log');run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'T2760-CP-capture.nro','--nacp='+str(R/'out/t2643/F4.nacp')],'elf2nro.log');run(['python3',W/'scripts/check_nro.py',O/'T2760-CP-capture.nro',O/'switch-nx2.elf'],'check_nro.log')
for row in frozen:assert sha(row['path'])==row['sha256'] and sha(row['receipt_path'])==row['receipt_sha256']
for p,h in selected.items():assert sha(p)==h
(O/'verification.json').write_text(json.dumps(dict(status='LINK_CHECK_NRO_PASS',artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','T2760-CP-capture.nro']},identity_sha256=sha(O/'identity.json')),indent=2)+'\n');print('CHECK_NRO PASS',flush=True)
