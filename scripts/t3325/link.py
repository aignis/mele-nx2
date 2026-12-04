"""Clean link of current integrated partial diagnostic; no clock-contract coverage claim."""
import json,subprocess,hashlib,shutil,shlex,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3325';B=Path('/mnt/v/masseffect/build/t3325');B.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(R/'out/t3280/link-selection.json');current=load(R/'out/t3320/selection.json');rows=load(O/'objects.json')['objects']+[x for x in current['updated_objects']if x['eligible']]+current['objects']
# E3/E4 four eligible source-matched objects plus rebuilt runtime/HUD/capture.
rows += [dict(member='backend.cpp.o',path=str(R/'out/t3312/backend.cpp.o')),dict(member='t8_diag_switches.cpp.o',path=str(R/'out/t3312/t8_diag_switches.cpp.o'))]
for row in rows:
 row.setdefault('member',Path(row['path']).name);row.setdefault('receipt',row['path']+'.receipt.json');row['sha256']=sha(row['path']);rec=load(row['receipt']);assert row['sha256']==rec['object']['sha256']
 row['receipt_sha256']=sha(row['receipt'])
rows += load(O/'exit-objects.json')['objects']
rows=list({r['member']:r for r in rows}.values())
archive=O/'libvideocore-t3325.a';shutil.copyfile(d['archive']['archive'],archive)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),*[x['path']for x in rows if x['member'].endswith('.cpp.o')]],check=True)
repl={d['archive']['archive']:str(archive)};extra=[]
for row in rows:
 if row['member'].endswith('.cpp.o'):continue
 old=[p for p in d['selected']['switch']if Path(p).name==row['member']]
 if old:repl[old[0]]=row['path']
 else:extra.append(row['path'])
for old,new in repl.items():del d['selected']['switch'][old];d['selected']['switch'][new]=sha(new)
for p in extra:d['selected']['switch'][p]=sha(p)
d['objects']=[x for x in d['objects']if x['member']not in {r['member']for r in rows}]+rows;d['archive']=dict(archive=str(archive),archive_sha256=sha(archive));d['source_commit']=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3325-candidate'],text=True).strip()
cmd=[repl.get(a,a)for a in d['commands']['switch']];idx=cmd.index(str(archive));cmd[idx:idx]=extra;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];d['commands']['switch']=cmd
for p,h in d['selected']['switch'].items():assert sha(p)==h
(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3325').replace('T3158-T3232-ME1.nro','T3325-PARTIAL-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3325/link.py')))

