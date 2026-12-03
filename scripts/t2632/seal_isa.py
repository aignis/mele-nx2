from pathlib import Path
import hashlib,json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2632';D=Path('metadata/tasks/T2632');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows={}
for kind in ['isa','isa-driver']:
 p=O/kind/'receipt.json';x=json.loads(p.read_text());assert x['forbidden']==0 and x['observed_sme_sve']==0 and not x['new_veneers'];assert all(sha(O/n)==h for n,h in x['artifacts'].items());shutil.copy2(p,D/(kind+'.json'));rows[kind]=dict(receipt=str(p.relative_to(R)),sha256=sha(p),words=x['linked_words'],spans=x['linked_spans'])
p=D/'package.json';x=json.loads(p.read_text());x['status']='LINK_QEMU_CHECK_NRO_ISA_PASS_REVIEW_PENDING_HOLD';x['isa']=rows;x['hold']='No FTP; T2638 recomposition, R1 cause and persistent visible instrumentation pending';p.write_text(json.dumps(x,indent=2)+'\n')
(O/'package.json').write_text(json.dumps(x,indent=2)+'\n');print(rows)
