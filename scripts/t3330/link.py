"""Clean final clock-ledger composition, preserving incomplete runtime coverage."""
import json,subprocess,hashlib,shutil,shlex,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3330';B=Path('/mnt/v/masseffect/build/t3330');B.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3330-complete'],text=True).strip();d=load(R/'out/t3325/link-selection.json');rows=load(O/'objects.json')['objects']+load(R/'out/t3324/objects.json')['objects'];repl={};extra=[]
for row in rows:
 assert sha(row['path'])==row['sha256'];rec=load(row['receipt'])
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  h=hashlib.sha256(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',C+':'+x['git_path']])).hexdigest();assert h==x['sha256_after'],x['git_path']
 old=[p for p in d['selected']['switch']if Path(p).name==row['member']]
 if old:assert len(old)==1;repl[old[0]]=row['path']
 else:extra.append(row['path'])
for old,new in repl.items():del d['selected']['switch'][old];d['selected']['switch'][new]=sha(new)
for p in extra:d['selected']['switch'][p]=sha(p)
d['objects']=[x for x in d['objects']if x['member']not in {r['member']for r in rows}]+rows;d['source_commit']=C;cmd=[repl.get(a,a)for a in d['commands']['switch']];idx=cmd.index(d['archive']['archive']);cmd[idx:idx]=extra;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd];d['commands']['switch']=cmd
for p,h in d['selected']['switch'].items():assert sha(p)==h
(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3330').replace('T3158-T3232-ME1.nro','T3330-CLOCK-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3330/link.py')))
