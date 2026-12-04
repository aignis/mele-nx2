"""Clean final clock-ledger composition, preserving incomplete runtime coverage."""
import json,subprocess,hashlib,shutil,shlex,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3336';B=Path('/mnt/v/masseffect/build/t3336');B.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3336-joint-candidate'],text=True).strip();d=load(R/'out/t3330/link-selection.json');rows=load(R/'out/t3334/objects.json')['objects'];backend=dict(member='backend.cpp.o',path=str(R/'out/t3336/backend.cpp.o'),receipt=str(R/'out/t3336/backend.cpp.o.receipt.json'));backend.update(sha256=sha(backend['path']),receipt_sha256=sha(backend['receipt']));rows.append(backend);repl={};extra=[]
assert not load(O/'dependency-gate.json')['rebuild']
archive=O/'libvideocore-t3336.a';shutil.copyfile(d['archive']['archive'],archive);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),backend['path']],check=True);repl[d['archive']['archive']]=str(archive)
for row in rows:
 assert sha(row['path'])==row['sha256'];rec=load(row['receipt'])
 assert sha(row['path'])==rec['object']['sha256']
 if row['member']=='backend.cpp.o':continue
 old=[p for p in d['selected']['switch']if Path(p).name==row['member']]
 if old:assert len(old)==1;repl[old[0]]=row['path']
 else:extra.append(row['path'])
for old,new in repl.items():del d['selected']['switch'][old];d['selected']['switch'][new]=sha(new)
for p in extra:d['selected']['switch'][p]=sha(p)
d['objects']=[x for x in d['objects']if x['member']not in {r['member']for r in rows}]+rows;d['source_commit']=C;d['archive']=dict(archive=str(archive),archive_sha256=sha(archive));d['dependency_gate']=str(O/'dependency-gate.json');cmd=[repl.get(a,a)for a in d['commands']['switch']];idx=cmd.index(d['archive']['archive']);cmd[idx:idx]=extra;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];d['commands']['switch']=cmd
for p,h in d['selected']['switch'].items():assert sha(p)==h
(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3336').replace('T3158-T3232-ME1.nro','T3336-JOINT-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3336/link.py')))


