"""Clean selected link and structural NRO verification, no FTP."""
import json,subprocess,hashlib,os,shlex,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3264';B=Path('/mnt/v/masseffect/build/t3264');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=json.loads((R/'out/t3232/link-selection.json').read_text());h=json.loads((O/'handoff.json').read_text());replacements={};extra=[]
for row in h['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 old=[p for p in d['selected']['switch'] if Path(p).name==row['member']]
 if old:
  assert len(old)==1;replacements[old[0]]=row['path'];del d['selected']['switch'][old[0]]
 else:extra.append(row['path'])
 d['selected']['switch'][row['path']]=row['sha256'];d['objects']=[x for x in d['objects']if x['member']!=row['member']]+[row]
cmd=[replacements.get(a,a) for a in d['commands']['switch']];idx=cmd.index(d['archive']['archive']);cmd[idx:idx]=extra;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map') if a.startswith('-Wl,-Map,') else a)for a in cmd]
d['commands']['switch']=cmd;d['source_commit']=h['commit'];d['backend_retained_exact_source']=h['backend_retained_exact_source'];(O/'link-selection.json').write_text(json.dumps(d,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
for p,digest in d['selected']['switch'].items():assert sha(p)==digest,p
os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env'])
p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
loads={l[5:].strip() for l in (B/'switch.map').read_text().splitlines() if l.startswith('LOAD ')};assert set(d['selected']['switch'])<=loads
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3264').replace('T3158-T3232-ME1.nro','T3264-OFF-ME1.nro');exec(compile(s,'T3264 package','exec'),dict(__file__=str(W/'scripts/t3264/link.py')))
print('PASS clean run-link, selected hashes/map, check_nro')
