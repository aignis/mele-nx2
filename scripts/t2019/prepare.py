"""Prepare the effective F1 object selection; never link without 1.5 production and T2013."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
R=Path('V:/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2019-f1-compose';O.mkdir(exist_ok=True)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def win(p):return Path(p.replace('/mnt/v/','V:/'))
a=read(R/'out/t1987-hle-routing/compose-recipe.json');b=read(R/'out/t1999-terminal-counters/compose-recipe.json');selected={}
for task,rows,root in [('T1987',a['objects'],R/'out/t1987-hle-routing/objects/a54fdeec'),('T1999',b['replace_as_set'],R/'out/t1999-terminal-counters/objects/20810436')]:
 for row in rows:
  name=row['object'];p=root/name;receipt=win(row['receipt']);rec=read(receipt);assert sha(p)==row['sha256']==rec['object']['sha256'];assert rec['compile_returncode']==0
  selected[name]=dict(task=task,path=str(p),sha256=sha(p),receipt=str(receipt),receipt_sha256=sha(receipt))
assert len(selected)==9 and selected['lift_dispatch.o']['task']=='T1999'
assert all(selected[x['object']]['task']=='T1999' for x in b['replace_as_set'])
base=read(R/'out/t1992-f1a/link-command.json');counts={name:sum(Path(t).name==name for t in base['command']) for name in selected};assert all(x==1 for x in counts.values()),counts
nro=R/'out/t1992-f1a/F1a-quota-no-profiler-ME1.nro';assert sha(nro)=='86534861b6b60512baed8b46c979a674bf1ad81557ec8ca823e3a33b5a4c7054'
recipe=dict(task='T2019',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),integration_source_commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip(),base_link='out/t1992-f1a/link-command.json',base_link_sha256=sha(R/'out/t1992-f1a/link-command.json'),selected=selected,objects_ready=False,link_allowed=False,pending=['E4 production1.5 delivery and effective replacement objects','T2013 directed bank receipt and production-contract applicability'],selection_rule='Start F1a explicit link command; replace 1.3 set, then all five 1.4 objects (T1999 dispatch supersedes T1987); apply accepted1.5 replacements last with source/object binding. Never mix older versions within an effective set.',next_gates=['Integrate1.5 from integration/me1 and verify receipt objects/source snapshot','Link only from integration/me1 exact commit','Reuse directed banks; QEMU/check_nro/structural startup','Single review and ISA in parallel','Thor restoration before FTP'],baseline_preserved=dict(path=str(nro),sha256=sha(nro)),known_gap='Inherited corpus generator provenance remains unaccredited',disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']})
(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('READY_1_3_AND_1_4',len(selected),'LINK_BLOCKED_PENDING_1_5_T2013')
