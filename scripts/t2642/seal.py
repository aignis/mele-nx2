from pathlib import Path
import hashlib,json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2642';P=R/'out/t2632';D=Path('metadata/tasks/T2642');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((P/'identity.json').read_text())['selected']['switch'];b=json.loads((O/'identity.json').read_text())['selected']['switch']
normalize=lambda d:{Path(p).name.replace('libvideocore-t2632.a','renderer.a').replace('libvideocore-t2642.a','renderer.a'):h for p,h in d.items()}
x,y=normalize(a),normalize(b);assert x.keys()==y.keys();assert [k for k in x if x[k]!=y[k]]==['renderer.a']
for p,h in b.items():assert sha(Path(p.replace('/mnt/v/','V:/')))==h
v=json.loads((O/'verification.json').read_text());q=json.loads((O/'tests/qemu.json').read_text())
for n in ['identity.json','verification.json']:shutil.copy2(O/n,D/n)
pkg=dict(task='T2642',status='LINK_QEMU_CHECK_NRO_PASS_ISA_REVIEW_PENDING',candidate=v['artifacts']['F4-R3-ME1.nro'],local='out/t2642/F4-R3-ME1.nro',elf=v['artifacts']['switch-nx2.elf'],delta='Only R3 Liverpool recompiled with historical scanner; 186 prior archive members unchanged; driver V1 unchanged',prior_candidate_preserved=sha(P/'F4-R3-ME1.nro'),qemu=q,hold='No FTP; R1 cause and persistent visible instrumentation pending')
(D/'package.json').write_text(json.dumps(pkg,indent=2)+'\n');(O/'package.json').write_text(json.dumps(pkg,indent=2)+'\n');print(json.dumps(pkg))
